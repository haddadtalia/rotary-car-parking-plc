# Rotary Car Parking System — PLC-Controlled Scale Model

![PLC](https://img.shields.io/badge/PLC-Delta%20DVP--12SA2-0E9F9A)
![Ladder](https://img.shields.io/badge/Ladder-ISPSoft-16243B)
![Python](https://img.shields.io/badge/Python-Modbus%20ASCII-3776AB?logo=python&logoColor=white)
![Arduino](https://img.shields.io/badge/Arduino-MFRC522%20RFID-00979D?logo=arduino&logoColor=white)
![Course](https://img.shields.io/badge/MCE%20520-Sensors%20%26%20Instrumentation-555)

A five-platform **vertical rotary (carousel) car park** built as a scale model and controlled by an industrial **Delta DVP-12SA2 PLC**. A driver taps an RFID card at the entrance; the PLC decides whether it is a parking or a retrieval, picks the nearest free platform (or the one holding that card), turns the loop the **shortest way**, and runs the entrance gate with sensor interlocks.

<p align="center">
  <img src="images/prototype.jpg" alt="Hand-built wooden rotary car park with five platforms on a belt loop" width="420">
</p>

> Final project for **MCE 520 – Sensors and Instrumentation**, Mechatronics Engineering, Université La Sagesse (Fall 2026).

---

## Highlights

- **All decisions live in the PLC.** Slot selection, the card-to-platform table and every interlock run in plain step-bit logic. The laptop only identifies the card.
- **Shortest-path rotation.** The target is never more than **2 platform steps** away in either direction.
- **Sensor-based positioning.** Steps are counted on the platform IR sensor edge (X7 OFF → ON), not on stepper pulses, so belt slip does not shift the platform table.
- **Rolling platform table.** `D500` always describes the platform at the entrance; every counted step shifts the table by one place, so it follows the physical loop.
- **Gate safety.** The loop never turns with the gate open, and the gate never closes while the entrance sensor sees a car.
- **Fault handling.** If no platform reaches X7 within 5 s, the stepper stops and the PLC reports fault code `90`.
- **Low cost.** The wooden frame, belt loop and gears are all hand-built, with no 3D-printed parts.

## System Architecture

![System block diagram](images/block-diagram.jpg)

| Subsystem | Components |
|---|---|
| Controller | Delta DVP-12SA2 PLC (transistor outputs) |
| Identification | MFRC522 RFID reader → Arduino Uno → laptop (Python) |
| Loop drive | NEMA 17 stepper (JK42HS40-1704) + TB6600 driver, belt on two gears |
| Gate drive | DC gear motor switched by two relays wired as an H-bridge |
| Sensing | 2 × E18-D80NK IR sensors, 2 × D4MC-1020 limit switches, 3 push buttons |
| Power | 24 V DC supply, 5 V buck converter (LM2596), isolated 12 V battery for the gate |

### How a card scan becomes a movement

```mermaid
sequenceDiagram
    participant D as Driver
    participant A as MFRC522 + Arduino
    participant P as Python (laptop)
    participant C as Delta PLC
    D->>A: Tap RFID card
    A->>P: UID over USB serial
    P->>C: Read state (D102, ready bits, D500–D505)
    P->>C: Write card number 1–5 into D100 (Modbus ASCII)
    C-->>P: Acceptance (M20 ON, D110 = card) within 2 s
    C->>C: Park or retrieve? Select target platform
    C->>C: Rotate shortest way (≤ 2 steps, counted on X7)
    C->>C: Open gate → car passes X3 → close after 5 s clear
```

## Hardware

**Frame:** wooden, 70 × 45 × 35 cm, with five platforms equally spaced on a closed belt loop between two bearing-mounted gears.

### PLC I/O assignment

| Point | Device | Function |
|---|---|---|
| X0 | Limit switch D4MC-1020 | Gate fully open |
| X1 | Limit switch D4MC-1020 | Gate fully closed |
| X3 | IR sensor E18-D80NK (via relay 3) | Car waiting at the entrance |
| X4 | Push button | CONFIRM after leaving the car |
| X5 | Push button | START / resume |
| X6 | Push button | STOP / pause |
| X7 | IR sensor E18-D80NK (via relay 4) | Platform aligned with the entrance |
| Y0 | TB6600 PUL− | Stepper pulses (`PLSY`, 800 pulses/s) |
| Y1 | TB6600 DIR− | Stepper direction |
| Y2 | Relay IN1 | Gate motor OPEN |
| Y3 | Relay IN2 | Gate motor CLOSE |

![Electrical schematic](images/electrical-schematic.png)

More detail, including interfacing notes (sinking outputs to the TB6600, 5 V IR sensors to 24 V inputs, and the relay H-bridge), is in [`hardware/`](hardware/).

## Control Logic

> **About the code.** The model was demonstrated with a 57-network ladder program that is not in this repository. The code here is a cleaner 50-network version, rewritten from the project report with the same PLC, I/O, registers and sequence. It passes 18 simulated tests, but has not been compiled in ISPSoft or run on the model.

The program ([`plc/`](plc/)) runs this sequence for every card:

1. **Decide:** if the card is already in the table, it is a **retrieval**. If it is new and X3 sees a car, it is a **parking**. Otherwise the scan is ignored.
2. **Select the target:** for a retrieval, the platform holding the card. For a parking, the entrance platform if free, then one step away (clockwise first), then two steps away.
3. **Rotate:** turn the loop the shortest way with the gate closed, at most two steps.
4. **Gate:** open until X0, let the car pass X3, then close until X1 once X3 has been clear for 5 s.
5. **Record:** for a parking, save the card on the platform after CONFIRM. For a retrieval, clear the platform.

**Rolling platform table.** The five registers move with the loop:

```
          D502      D501     [ D500 ]     D504      D503
        2 steps   1 step     ENTRANCE    1 step   2 steps
        ◄──────── clockwise ─────┼───── counter-clockwise ────────►
```

`0` = free, `1–5` = card number. `D505` holds the number of the platform at the entrance.

<details>
<summary><b>Flow chart</b></summary>

![Flow chart](images/flowchart.png)

</details>

## PC ↔ PLC Link

The Python program ([`python/`](python/)) talks straight to the PLC programming port (COM1) in **Modbus ASCII, 9600 baud, 7E1, station 1**, and checks the checksum, station and function code of every reply. It sends a card to the PLC only when every interlock passes:

| Check | Condition |
|---|---|
| PLC ready | M64 ON, not paused (M2 OFF), no stepper fault (M50 OFF), D102 ∈ {1, 11, 20} |
| Retrieval | Card is registered **and** found in D500–D504 |
| Parking | Car at the entrance (D102 = 11) and at least one free platform |
| Final check | Ready bits and D102 re-read just before sending; D100 must be 0 |
| Acceptance | PLC confirms within 2 s (M20 ON and D110 = card number) |

Scans that arrive while the PLC is busy are discarded, and only one scan is held at a time. Card registrations persist between sessions in a local file and can only be reset when no car is parked.

## Testing & Results

**Automated tests of the code in this repository:** the real PC program talks Modbus ASCII to a simulated PLC running `plc/rotary_parking.il`, attached to a model of the loop, gate and cars.

```bash
pip install -r python/requirements.txt pytest
pytest tests
```

The 18 tests cover filling and emptying the parking, shortest path, gate safety, STOP/START, the stepper fault, bad cards, corrupted replies and 200 random operations.

**Original program in the ISPSoft simulator:** it was verified in the ISPSoft DVP simulator (via COMMGR) before any wiring. Inputs were forced from the device monitor to stand in for the sensors, and card numbers were written into D100 to stand in for the laptop. All 8 scenarios passed: initialization, card identification, parking allocation, retrieval, shortest path, gate cycle, STOP/START and the stepper fault.

**Original program on the model (10 parking and retrieval trials):**

| Metric | Result |
|---|---|
| Platform alignment | **10/10 (100%)** |
| Gate cycle correct | 9/10 (90%) |
| Card record correct | 9/10 (90%) |
| Cycle time | 12–22 s (mean ≈ 17 s over 9 completed cycles) |

**Motor speed:** with 200 steps/rev and 1/8 microstepping, an 800 Hz pulse train gives
n = 800 / (200 × 8) = **0.5 rev/s = 30 rpm**.

## Limitations & Future Work

| Limitation | Planned improvement |
|---|---|
| Platform table is cleared at power-up | D500–D505 are in the PLC's latched range, so keep them and re-check the alignment at restart |
| STOP is a PLC input only | Add a hardware emergency stop that cuts motor power |
| Gate TT motor (3–6 V) runs from 12 V | Add a buck converter set to 6 V |
| One IR sensor positions the whole loop, so a missed edge shifts the table | Add redundant position sensing |
| Driver gets no visual feedback | Add an HMI or display at the entrance |

## Repository Structure

```
rotary-car-parking-plc/
├── README.md
├── docs/
│   ├── Rotary_Car_Parking_Report.pdf        # full technical report
│   └── Rotary_Car_Parking_Presentation.pdf  # final presentation
├── images/                                  # photo, block diagram, schematic, flow chart
├── hardware/                                # BOM, wiring and interfacing notes
├── plc/                                     # PLC program (instruction list) + register map
├── python/                                  # PC ↔ PLC Modbus ASCII program
├── arduino/                                 # MFRC522 RFID reader sketch
└── tests/                                   # simulator and tests, no hardware needed
```

## Documentation

- 📄 [Full technical report (PDF)](docs/Rotary_Car_Parking_Report.pdf): literature review, design, schematic, software, simulation and measurements
- 📊 [Final presentation (PDF)](docs/Rotary_Car_Parking_Presentation.pdf)

## Team

- **Talia Haddad**: [github.com/haddadtalia](https://github.com/haddadtalia)
- Mira Moussallem
- Karl El Assouad
- Charbel El Machaalany

**Instructor:** Eng. Fady Sleiman, Mechatronics Engineering Department, Université La Sagesse.

## References

1. D. Anggoro, N. M. Rusman and S. Syufrijal, "Prototipe Sistem Parkir Mobil Berputar Berbasis PLC," *Autocracy: Jurnal Otomasi, Kendali, dan Aplikasi Industri*, vol. 3, no. 1, pp. 59–72, 2016.
2. K. Selvakumar et al., "Control system of automatic garage using programmable logic controller," *TELKOMNIKA*, vol. 18, no. 5, pp. 2654–2664, 2020.
3. M. Kaci et al., "Effective smart rotary parking management in urban areas," *The Journal of Engineering and Exact Sciences*, vol. 10, no. 9, 2024.

## License

Code is released under the [MIT License](LICENSE). The report, presentation and images © 2026 the project team.
