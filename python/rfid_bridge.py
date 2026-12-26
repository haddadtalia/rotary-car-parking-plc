"""Links the RFID reader (Arduino, USB) to the PLC (COM1, Modbus ASCII 9600 7E1, station 1).

The PC only turns a card UID into a number 1-5. Every parking decision is made in the PLC.

Run:       python rfid_bridge.py --plc COM3 --rfid COM5
Commands:  status | reset (forget all cards, only when the parking is empty) | quit

Close ISPSoft and COMMGR first: only one program can use the PLC port.
"""
import argparse
import json
import queue
import sys
import threading
import time
from pathlib import Path

STATES = {0: "starting or paused", 1: "ready", 10: "loop turning", 11: "car waiting: tap a card",
          12: "gate cycle", 15: "waiting for CONFIRM", 20: "parking full", 90: "stepper fault: press START"}
D_CARD, D_STATE, D_ACTIVE, D_TABLE = 100, 102, 110, 500
M_PAUSED, M_BUSY, M_FAULT, M_READY = 2, 20, 50, 64


class LinkError(Exception):
    pass


class DeltaPLC:
    """Minimal Modbus ASCII master for a Delta DVP PLC."""

    def __init__(self, port, station=1):
        self.port, self.station = port, station

    def _ask(self, function, address, value):
        body = bytes([self.station, function]) + address.to_bytes(2, "big") + (value & 0xFFFF).to_bytes(2, "big")
        body += bytes([-sum(body) & 0xFF])                       # LRC checksum
        self.port.reset_input_buffer()
        self.port.write(b":" + body.hex().upper().encode() + b"\r\n")
        line = self.port.read_until(b"\r\n")
        try:
            reply = bytes.fromhex(line.strip().lstrip(b":").decode("ascii"))
        except ValueError:
            raise LinkError("unreadable reply") from None
        if len(reply) < 4 or sum(reply) & 0xFF:
            raise LinkError("no reply or bad checksum")
        if reply[0] != self.station or reply[1] != function:
            raise LinkError(f"unexpected reply from the PLC: {reply.hex()}")
        return reply[2:-1]

    def read_d(self, first, count=1):
        data = self._ask(3, 0x1000 + first, count)
        if data[0] != 2 * count or len(data) != 1 + 2 * count:
            raise LinkError("wrong reply length")
        return [int.from_bytes(data[i:i + 2], "big") for i in range(1, len(data), 2)]

    def read_m(self, number):
        return bool(self._ask(1, 0x0800 + number, 1)[1] & 1)

    def write_d(self, number, value):
        self._ask(6, 0x1000 + number, value)


class Bridge:
    def __init__(self, plc, cards_file="cards.json", say=print, sleep=time.sleep):
        self.plc, self.file, self.say, self.sleep = plc, Path(cards_file), say, sleep
        self.cards = json.loads(self.file.read_text()) if self.file.exists() else {}
        self.last_state = None

    def save(self):
        temp = self.file.with_suffix(".tmp")
        temp.write_text(json.dumps(self.cards, indent=2))
        temp.replace(self.file)

    def ready_state(self):
        """D102 if the PLC can take a card, otherwise None."""
        if not self.plc.read_m(M_READY) or self.plc.read_m(M_PAUSED) or self.plc.read_m(M_FAULT):
            return None
        state = self.plc.read_d(D_STATE)[0]
        return state if state in (1, 11, 20) else None

    def card(self, uid):
        """Handles one scan. Returns True if the PLC started an operation."""
        state = self.ready_state()
        if state is None:
            self.say("PLC busy, scan ignored")
            return False
        table = self.plc.read_d(D_TABLE, 5)
        number = self.cards.get(uid)
        retrieval = number is not None and number in table
        if not retrieval:
            if 0 not in table:
                self.say("Parking full")
                return False
            if state != 11:
                self.say("No car at the entrance")
                return False
            if number is None:
                free = set(range(1, 6)) - set(self.cards.values()) - set(table)
                if not free:
                    self.say("Five cards are already registered")
                    return False
                number = min(free)
        if self.ready_state() != state or self.plc.read_d(D_CARD)[0] != 0:
            self.say("PLC changed state, tap again")
            return False
        self.plc.write_d(D_CARD, number)
        for _ in range(10):                                      # up to 2 s
            if self.plc.read_m(M_BUSY) and self.plc.read_d(D_ACTIVE)[0] == number:
                if uid not in self.cards:
                    self.cards[uid] = number
                    self.save()
                self.say(f"Card {number}: {'retrieval' if retrieval else 'parking'} started")
                return True
            self.sleep(0.2)
        self.say("The PLC did not accept the card")
        return False

    def poll(self):
        state = self.plc.read_d(D_STATE)[0]
        if state != self.last_state:
            self.say(f"[PLC] {STATES.get(state, state)}")
            self.last_state = state

    def command(self, text):
        if text == "status":
            d = self.plc.read_d(D_TABLE, 6)
            self.say(f"platform {d[5]} at the entrance, table {d[:5]}, {len(self.cards)} card(s) registered")
        elif text == "reset":
            if self.ready_state() is None or any(self.plc.read_d(D_TABLE, 5)):
                self.say("Refused: the PLC must be ready and the parking empty")
            else:
                self.cards = {}
                self.save()
                self.say("All cards forgotten")
        elif text:
            self.say("Commands: status, reset, quit")


def main():
    import serial
    ap = argparse.ArgumentParser(description="RFID to PLC bridge")
    ap.add_argument("--plc", required=True, help="PLC port, e.g. COM3")
    ap.add_argument("--rfid", required=True, help="Arduino port, e.g. COM5")
    a = ap.parse_args()
    bridge = Bridge(DeltaPLC(serial.Serial(a.plc, 9600, bytesize=7, parity="E", stopbits=1, timeout=0.5)))
    reader = serial.Serial(a.rfid, 9600, timeout=1)
    scans, commands = queue.Queue(maxsize=1), queue.Queue()

    def read_cards():
        while True:
            line = reader.readline().decode("ascii", "ignore").strip()
            if line.startswith("UID:"):
                try:
                    scans.put_nowait(line[4:])
                except queue.Full:
                    pass                                         # only one scan is held

    def read_keyboard():
        for line in sys.stdin:
            commands.put(line.strip().lower())

    for task in (read_cards, read_keyboard):
        threading.Thread(target=task, daemon=True).start()
    while True:
        try:
            bridge.poll()
            if not commands.empty():
                text = commands.get()
                if text == "quit":
                    return
                bridge.command(text)
            if not scans.empty():
                bridge.card(scans.get())
        except LinkError as e:
            print("Link:", e)
        time.sleep(0.2)


if __name__ == "__main__":
    main()
