"""Small simulator: runs plc/rotary_parking.il against a model of the parking, and answers Modbus ASCII."""
from pathlib import Path

PROGRAM = Path(__file__).resolve().parent.parent / "plc" / "rotary_parking.il"
OPS = {"=": lambda a, b: a == b, ">": lambda a, b: a > b, "<": lambda a, b: a < b}


class PLC:
    SCAN = 0.01                                     # s

    def __init__(self):
        lines = (x.split("//")[0].split() for x in PROGRAM.read_text().splitlines())
        self.code = [x for x in lines if x]
        self.bit, self.d, self.acc = {}, {}, {}
        self.first, self.pulsing = True, False

    def value(self, x):
        return int(x[1:]) if x[0] == "K" else self.d.get(x, 0)

    def scan(self):
        b = self.bit
        b["M1000"], b["M1002"] = True, self.first
        self.first, self.pulsing, on = False, False, False
        for op, *a in self.code:
            if op == "END":
                break
            if op[-1] in OPS:
                r = OPS[op[-1]](self.value(a[0]), self.value(a[1]))
                on = r if op[:-1] == "LD" else on and r
            elif op == "LD": on = b.get(a[0], False)
            elif op == "AND": on = on and b.get(a[0], False)
            elif op == "ANI": on = on and not b.get(a[0], False)
            elif op == "OR": on = on or b.get(a[0], False)
            elif op == "OUT": b[a[0]] = on
            elif op == "TMR":
                t = self.acc[a[0]] = self.acc.get(a[0], 0) + self.SCAN if on else 0
                b[a[0]] = on and t >= int(a[1][1:]) * 0.1 - 1e-9
            elif op == "PLSY": self.pulsing = on
            elif op in ("SET", "RST", "MOV", "ZRST", "ADD", "SUB"):
                if not on: continue
                if op in ("SET", "RST"): b[a[0]] = op == "SET"
                elif op == "MOV": self.d[a[1]] = self.value(a[0])
                elif op == "ZRST":
                    for k in range(int(a[0][1:]), int(a[1][1:]) + 1): self.d[f"D{k}"] = 0
                else:
                    y = self.value(a[1])
                    self.d[a[2]] = self.value(a[0]) + (y if op == "ADD" else -y)
            else:
                raise ValueError(f"unknown instruction {op}")


class Parking:
    """Loop, gate and cars. Position is in platform steps, clockwise positive."""

    def __init__(self, start=0.4):
        self.plc = PLC()
        self.pos, self.gate, self.time = start, 0.0, 0.0      # gate 0 = closed, 1 = open
        self.jam = self.blocked = False
        self.pressed = set()
        self.violations = []

    def entrance(self):                                       # physical platform 0-4 at the entrance
        return round(self.pos) % 5

    def step(self):
        p, b = self.plc, self.plc.bit
        b["X0"], b["X1"] = self.gate >= 1, self.gate <= 0
        b["X3"], b["X7"] = self.blocked, abs(self.pos - round(self.pos)) < 0.04
        for x in ("X4", "X5", "X6"): b[x] = x in self.pressed
        p.scan()
        if p.pulsing and not self.jam:
            self.pos += (-1 if b.get("Y1") else 1) * p.SCAN / 1.5          # 1.5 s per platform
        self.gate = min(1, max(0, self.gate + (b.get("Y2", 0) - b.get("Y3", 0)) * p.SCAN / 1.0))
        if p.pulsing and self.gate > 0: self.violations.append("loop turned with the gate open")
        if b.get("Y3") and self.blocked: self.violations.append("gate closed on a car")
        if b.get("Y2") and b.get("Y3"): self.violations.append("gate driven both ways")
        self.time += p.SCAN

    def run(self, seconds):
        for _ in range(round(seconds / self.plc.SCAN)): self.step()

    def until(self, cond, limit=40):
        end = self.time + limit
        while not cond():
            if self.time > end: raise TimeoutError(f"state {self.plc.d.get('D102')} after {limit} s")
            self.step()

    def press(self, x, seconds=0.1):
        self.pressed.add(x); self.run(seconds); self.pressed.discard(x); self.run(0.05)


class FakeSerial:
    """Stands in for the COM port: decodes real Modbus ASCII frames against the simulated PLC."""

    def __init__(self, parking):
        self.k, self.out, self.corrupt = parking, b"", False

    def reset_input_buffer(self): self.out = b""

    def write(self, frame):
        assert frame[:1] == b":" and frame[-2:] == b"\r\n"
        raw = bytes.fromhex(frame[1:-2].decode())
        assert sum(raw) & 0xFF == 0, "bad checksum from the PC"
        self.k.run(0.05)                                      # the PLC keeps scanning meanwhile
        _, fc, addr, n = raw[0], raw[1], raw[2] << 8 | raw[3], raw[4] << 8 | raw[5]
        p = self.k.plc
        if fc == 3:
            body = b"".join((p.d.get(f"D{addr - 0x1000 + i}", 0) & 0xFFFF).to_bytes(2, "big") for i in range(n))
            r = bytes([1, 3, len(body)]) + body
        elif fc == 1:
            assert n <= 8
            v = sum(bool(p.bit.get(f"M{addr - 0x800 + i}")) << i for i in range(n))
            r = bytes([1, 1, 1, v])
        elif fc == 6:
            p.d[f"D{addr - 0x1000}"] = n
            r = raw[:-1]
        else:
            r = bytes([1, fc | 0x80, 1])
        r += bytes([-sum(r) & 0xFF])
        self.out = b":" + r.hex().upper().encode() + b"\r\n"
        if self.corrupt: self.out = self.out[:-4] + b"00\r\n" if self.out[-4:-2] != b"00" else self.out[:-4] + b"11\r\n"

    def read_until(self, _): r, self.out = self.out, b""; return r
