# Hardware

## Bill of Materials

| Qty | Component | Role |
|---|---|---|
| 1 | Delta DVP-12SA2 PLC | Main controller (transistor outputs) |
| 1 | NEMA 17 stepper JK42HS40-1704 | Drives the platform loop |
| 1 | TB6600 stepper driver | Set to 1.5 A, 1/8 microstepping |
| 1 | DC TT gear motor | Entrance gate |
| 1 | 4-channel 5 V relay module | Relays 1–2: gate H-bridge · Relays 3–4: IR sensor isolation |
| 2 | E18-D80NK IR sensors (NPN) | Car at entrance (X3) · platform aligned (X7) |
| 2 | Omron D4MC-1020 limit switches | Gate open (X0) · gate closed (X1) |
| 3 | Push buttons (NO) | CONFIRM (X4) · START (X5) · STOP (X6) |
| 1 | MFRC522 RFID reader + cards | Driver identification |
| 1 | Arduino Uno | Reads card UIDs, sends them to the laptop over USB |
| 1 | USB-to-RS-232 cable | Laptop ↔ PLC programming port (COM1) |
| 1 | 24 V DC supply (≥ 3 A) | PLC, inputs, stepper driver |
| 1 | LM2596 buck converter (5 V) | Relay module and IR sensors |
| 1 | 12 V battery + 1 A fuse | Isolated gate motor supply |
| 2 | 2 kΩ ½ W resistors | Pull-ups for PUL+ / DIR+ |
| 1 | 100 nF capacitor | Noise suppression across the gate motor |
| — | Wood, timing belt, two gears, bearings | Frame (70 × 45 × 35 cm) and loop with 5 platforms |

## Interfacing Notes

**Sinking inputs.** S/S is tied to +24 V; every switch, button or relay contact pulls its X input to 0 V.

**PLC → TB6600.** The DVP-12SA2 outputs are sinking transistors, so PUL+ and DIR+ go to +24 V through 2 kΩ resistors, and Y0 / Y1 pull PUL− / DIR− to 0 V. Positioning does **not** rely on pulse counts. A step is counted each time X7 goes OFF → ON.

**5 V IR sensors → 24 V inputs.** Wiring the NPN outputs straight to the PLC would feed 24 V back into the 5 V supply. Instead, each sensor drives a relay (IN3, IN4), and the relay contact switches the PLC input.

**Gate H-bridge.** Relay 1 on → open (Y2). Relay 2 on → close (Y3). Both off → both motor leads tied to negative, which brakes the motor. No relay combination can short the 12 V supply.

**Grounds.** The 0 V of the 24 V and 5 V circuits are common. The 12 V gate circuit is kept isolated.

**RFID side.** The MFRC522 runs at 3.3 V (never 5 V) on the Arduino's SPI bus. The Arduino has no electrical connection to the PLC side.

## Schematic

![Electrical schematic](../images/electrical-schematic.png)
