// Sends the UID of each RFID card to the PC as "UID:04A1B2C3".
// Arduino Uno + MFRC522: SS D10, RST D9, MOSI D11, MISO D12, SCK D13, 3.3 V only.

#include <SPI.h>
#include <MFRC522.h>

const byte SS_PIN = 10;
const byte RST_PIN = 9;
const unsigned long REPEAT_MS = 2000;   // ignore the same card for 2 s

MFRC522 reader(SS_PIN, RST_PIN);
String lastUid = "";
unsigned long lastTime = 0;

void setup() {
  Serial.begin(9600);
  SPI.begin();
  reader.PCD_Init();
}

void loop() {
  if (!reader.PICC_IsNewCardPresent() || !reader.PICC_ReadCardSerial()) return;

  String uid = "";
  for (byte i = 0; i < reader.uid.size; i++) {
    if (reader.uid.uidByte[i] < 0x10) uid += '0';
    uid += String(reader.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();

  if (uid != lastUid || millis() - lastTime > REPEAT_MS) {
    Serial.println("UID:" + uid);
    lastUid = uid;
    lastTime = millis();
  }
  reader.PICC_HaltA();
  reader.PCD_StopCrypto1();
}
