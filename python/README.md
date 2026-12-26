# PC ↔ PLC Program (Python)

Program: [`rfid_bridge.py`](rfid_bridge.py)

Bridges the RFID reader and the PLC. The laptop only **identifies** cards. All parking decisions and the platform memory stay in the PLC, so the two can never disagree about where a car is parked.

## What It Does

The program runs three tasks in parallel:

1. **RFID reader:** reads card UIDs sent by the Arduino over USB serial.
2. **Keyboard:** reads operator commands: `status`, `reset`, `quit`.
3. **Main loop:** polls the PLC and sends cards when every interlock passes.

The first five different cards are registered as cards 1–5 in a local file, so each card keeps its number between sessions.

## Serial Settings (PLC side)

| Setting | Value |
|---|---|
| Port | PLC programming port COM1 (via USB-to-RS-232) |
| Protocol | Modbus ASCII |
| Frame | 9600 baud, 7 data bits, even parity, 1 stop bit |
| Station | 1 |

Every reply is checked for its LRC checksum, station and function code.

## Interlocks Before Sending a Card

- **PLC ready:** M64 ON, M2 OFF (not paused), M50 OFF (no fault), D102 ∈ {1, 11, 20}.
- **Retrieval:** card registered **and** found in D500–D504.
- **Parking:** car at the entrance (D102 = 11) and at least one free platform. A new card gets the lowest number that is neither registered nor still parked.
- **Final check:** ready bits and D102 re-read just before writing. The card is written into D100 only if D100 is 0.
- **Acceptance:** within 2 s, M20 must be ON and D110 must equal the card number. A new card is saved only after this.
- **Registration reset:** allowed only when no car is parked.

## Running

```bash
pip install -r requirements.txt
python rfid_bridge.py --plc COM3 --rfid COM5
```

Close ISPSoft / COMMGR first so the COM port is free.
