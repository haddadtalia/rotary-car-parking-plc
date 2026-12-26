# RFID Reader (Arduino Uno + MFRC522)

Reads the UID of each RFID card and sends it to the laptop over USB serial. The Arduino has **no electrical connection** to the PLC side.

## Wiring

| MFRC522 | Arduino Uno |
|---|---|
| 3.3V | 3.3V (never 5 V) |
| GND | GND |
| RST | D9 |
| SDA (SS) | D10 |
| MOSI | D11 |
| MISO | D12 |
| SCK | D13 |
| IRQ | not connected |

## Setup

1. In the Arduino IDE, install the **MFRC522** library (by GithubCommunity / miguelbalboa) from *Library Manager*.
2. Open [`rfid_reader/rfid_reader.ino`](rfid_reader/rfid_reader.ino), select **Arduino Uno** and its COM port, and upload.
3. Open the Serial Monitor at 9600 baud: tapping a card prints a line such as `UID:04A1B2C3`.
