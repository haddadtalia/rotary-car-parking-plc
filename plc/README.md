# PLC Program (Delta ISPSoft)

Ladder program for the **Delta DVP-12SA2**, written in ISPSoft as one program of **57 networks** (compiles with no errors). Memory bits (M) mark each step of the sequence instead of SFC, and data registers exchange values with the laptop.

## Program Layout

| Networks | Function |
|---|---|
| 1–7 | Power-up, START / STOP, initialization |
| 8–24 | Card processing and target selection |
| 25–38 | Platform counting, direction and pulse generation |
| 39–48 | Gate movement and completion |
| 49–57 | State code for Python |

## Register Map

| Register | Meaning |
|---|---|
| D100 | Card number written by the laptop (1–5), cleared by the PLC after use |
| D102 | State code read by the laptop (1 = ready, 10 = loop turning, 11 = car waiting, 20 = parking full, 90 = stepper fault) |
| D110 | Card number of the operation in progress |
| D500–D504 | Platform table: card parked on each platform (0 = free). D500 = entrance |
| D505 | Number of the platform at the entrance |
| M2 | System paused (STOP) |
| M20 | Operation accepted / in progress |
| M50 | Stepper fault |
| M64 | PLC ready |

On the DVP series, data register D0 maps to Modbus address 4096 (0x1000), so D100 is address 4196.

## Behaviour Notes

- **STOP** pauses the sequence. A moving gate stops immediately, and a turning loop finishes its current step first.
- **Stepper fault:** if X7 does not see the next platform within 5 s, the stepper stops and D102 = 90 until START is pressed again.
- `PLSY` sends 800 pulses/s on Y0 until X7 confirms the next platform.

## Simulation

The program was verified in the **ISPSoft DVP simulator** through COMMGR before any hardware was connected. Inputs were forced from the device monitoring table to play the role of the sensors (for example, when Y2 turned ON, X1 was forced OFF and X0 ON as if the gate had opened), and card numbers were written into D100 by hand.

## Opening the Project

1. Install Delta **ISPSoft** and **COMMGR**.
2. Open the `.isp` project in this folder.
3. To download to a real PLC, connect to COM1 through COMMGR. Close ISPSoft before running the Python program, because only one program can use the COM port at a time.
