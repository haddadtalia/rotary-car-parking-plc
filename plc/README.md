# PLC Program

[`rotary_parking.il`](rotary_parking.il) is the program for the **Delta DVP-12SA2** as an instruction list: **50 short networks**, one memory bit per step of the sequence, with a comment on each.

> This is not the 57-network ladder project that ran on the model. It was rewritten from the project report, with the same I/O, registers and sequence, and tested in simulation only. Compile it in ISPSoft and test each input and output before connecting motors.

| Networks | Function |
|---|---|
| 1–8 | Power-up, STOP / START, first alignment, card checks |
| 9–21 | Retrieval or parking, target selection |
| 22–33 | Direction, pulses, step counting, stepper fault |
| 34–42 | Gate cycle, save or clear the platform |
| 43–50 | State code for the PC |

## Register Map

| Register | Meaning |
|---|---|
| D100 | Card number written by the laptop (1–5), cleared by the PLC after use |
| D102 | State code read by the laptop (0 = starting or paused, 1 = ready, 10 = loop turning, 11 = car waiting, 12 = gate cycle, 15 = waiting for CONFIRM, 20 = parking full, 90 = stepper fault) |
| D120 | Platform steps left |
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

## Entering the Program

1. In **ISPSoft**, create a project for the DVP-SA2 and add a program (POU) in instruction list, or enter the networks as ladder.
2. Compile, then download through COMMGR on COM1.
3. Close ISPSoft and COMMGR before running the Python program. Only one program can use the port.

## Good to Know

- Constants need a capital K (`K30`). ISPSoft can read a small `k30` as a variable name.
- D500–D505 are in the range D408–D599, which this PLC keeps through a power cut by default. Network 1 clears them on purpose, because the cars may have been moved while the power was off.
