#include <SPI.h>
#include <MFRC522.h>

// ===== RC522 pins (ESP32 DevKit V1 – right side only) =====
#define SS_PIN     5    // RC522 SDA (SS)
#define RST_PIN    22   // RC522 RST
#define BUZZER_PIN 21   // Buzzer

MFRC522 mfrc522(SS_PIN, RST_PIN);

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println("ESP32 + RC522 UID Reader with Buzzer");
  Serial.println("Scan RFID card...");

  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  // VSPI pins
  SPI.begin(
    18,  // SCK
    19,  // MISO
    23,  // MOSI
    5    // SS
  );

  mfrc522.PCD_Init();
  Serial.println("RC522 initialized");
}

void beepBuzzer(int durationMs = 100) {
  digitalWrite(BUZZER_PIN, HIGH);
  delay(durationMs);
  digitalWrite(BUZZER_PIN, LOW);
}

void loop() {
  // Wait for a new card
  if (!mfrc522.PICC_IsNewCardPresent()) return;
  if (!mfrc522.PICC_ReadCardSerial()) return;

  // Read UID
  String uid = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    if (mfrc522.uid.uidByte[i] < 0x10) uid += "0";
    uid += String(mfrc522.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();

  Serial.println("---------------------");
  Serial.print("Card UID: ");
  Serial.println(uid);
  Serial.println("---------------------");

  // 🔊 Beep on successful scan
  beepBuzzer(120);

  // Stop reading current card
  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();

  delay(1500); // prevents multiple scans while holding card
}
