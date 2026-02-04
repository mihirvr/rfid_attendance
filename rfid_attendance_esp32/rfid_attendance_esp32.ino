/*
  RFID Attendance System - ESP32 + RC522

  Reads RFID UID and sends it to Flask server.
  Server maps UID → student and marks attendance.

  NOTE:
  127.0.0.1 means ESP32 itself, NOT your PC.
*/

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <SPI.h>
#include <MFRC522.h>

// ================= WiFi Configuration =================
const char* ssid = "Mihirr";
const char* password = "12345678";

// ================= Flask Server Configuration =================
const char* flask_server = "10.106.32.63";   // ⚠️ Localhost of ESP32
const int flask_port = 5000;
String flask_url = "http://" + String(flask_server) + ":" + String(flask_port) + "/mark_attendance";

// ================= RC522 + IO Pins =================
#define SS_PIN        5
#define RST_PIN       22
#define BUZZER_PIN    21

#define LED_WIFI      2
#define LED_SUCCESS   4
#define LED_ERROR     15   // fixed pin conflict

// ================= RC522 =================
MFRC522 mfrc522(SS_PIN, RST_PIN);

// ================= Timing =================
unsigned long lastCardRead = 0;
const unsigned long CARD_READ_DELAY = 3000;

unsigned long lastServerPing = 0;
const unsigned long SERVER_PING_INTERVAL = 30000;

// ================= Function Declarations =================
void connectToWiFi();
void testServerConnection();
void pingServer();
void sendAttendanceData(String uid);
void beepBuzzer(int durationMs = 100);
void blinkSuccess();
void blinkError();
void handleSerialCommands();

// ================= Setup =================
void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(LED_WIFI, OUTPUT);
  pinMode(LED_SUCCESS, OUTPUT);
  pinMode(LED_ERROR, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(LED_WIFI, LOW);
  digitalWrite(LED_SUCCESS, LOW);
  digitalWrite(LED_ERROR, LOW);
  digitalWrite(BUZZER_PIN, LOW);

  // SPI (VSPI pins)
  SPI.begin(18, 19, 23, SS_PIN);
  mfrc522.PCD_Init();

  byte version = mfrc522.PCD_ReadRegister(MFRC522::VersionReg);
  Serial.print("RC522 Version: 0x");
  Serial.println(version, HEX);

  if (version == 0x00 || version == 0xFF) {
    Serial.println("❌ RC522 not detected");
    blinkError();
  }

  connectToWiFi();

  // Startup beep
  beepBuzzer(150);
  delay(100);
  beepBuzzer(150);

  Serial.println("System ready. Scan RFID card.");
}

// ================= Loop =================
void loop() {
  handleSerialCommands();

  if (WiFi.status() != WL_CONNECTED) {
    connectToWiFi();
  }

  if (millis() - lastServerPing > SERVER_PING_INTERVAL) {
    pingServer();
    lastServerPing = millis();
  }

  if (millis() - lastCardRead < CARD_READ_DELAY) return;

  if (!mfrc522.PICC_IsNewCardPresent()) return;
  if (!mfrc522.PICC_ReadCardSerial()) return;

  String uid = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    if (mfrc522.uid.uidByte[i] < 0x10) uid += "0";
    uid += String(mfrc522.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();

  Serial.println("======================");
  Serial.println("Card detected");
  Serial.println("UID: " + uid);

  sendAttendanceData(uid);
  beepBuzzer(120);

  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();

  lastCardRead = millis();
}

// ================= WiFi =================
void connectToWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;

  Serial.print("Connecting to WiFi");
  WiFi.begin(ssid, password);

  for (int i = 0; i < 20 && WiFi.status() != WL_CONNECTED; i++) {
    delay(500);
    Serial.print(".");
    digitalWrite(LED_WIFI, !digitalRead(LED_WIFI));
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi connected");
    Serial.println(WiFi.localIP());
    digitalWrite(LED_WIFI, HIGH);
    testServerConnection();
  } else {
    Serial.println("\nWiFi failed");
    blinkError();
  }
}

// ================= Server Functions =================
void testServerConnection() {
  Serial.println("Testing server connection...");

  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  String url = "http://" + String(flask_server) + ":" + String(flask_port) + "/api/esp_status";
  http.begin(url);
  http.setTimeout(5000);

  int code = http.GET();
  if (code > 0) {
    Serial.println("Server reachable");
  } else {
    Serial.println("Server NOT reachable");
  }

  http.end();
}

void pingServer() {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  String url = "http://" + String(flask_server) + ":" + String(flask_port) + "/api/esp_status";
  http.begin(url);
  http.setTimeout(3000);
  http.GET();
  http.end();
}

void sendAttendanceData(String uid) {
  HTTPClient http;
  http.begin(flask_url);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(10000);

  StaticJsonDocument<256> doc;
  doc["rfid_uid"] = uid;

  String payload;
  serializeJson(doc, payload);

  int code = http.POST(payload);
  if (code > 0) {
    String response = http.getString();
    StaticJsonDocument<512> res;
    if (!deserializeJson(res, response) && res["success"]) {
      blinkSuccess();
    } else {
      blinkError();
    }
  } else {
    blinkError();
  }

  http.end();
}

// ================= Helpers =================
void beepBuzzer(int durationMs) {
  digitalWrite(BUZZER_PIN, HIGH);
  delay(durationMs);
  digitalWrite(BUZZER_PIN, LOW);
}

void blinkSuccess() {
  beepBuzzer(120);
  for (int i = 0; i < 2; i++) {
    digitalWrite(LED_SUCCESS, HIGH);
    delay(200);
    digitalWrite(LED_SUCCESS, LOW);
    delay(200);
  }
}

void blinkError() {
  for (int i = 0; i < 3; i++) {
    beepBuzzer(80);
    delay(80);
  }
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_ERROR, HIGH);
    delay(150);
    digitalWrite(LED_ERROR, LOW);
    delay(150);
  }
}

// ================= Serial Commands =================
void handleSerialCommands() {
  if (!Serial.available()) return;

  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  cmd.toLowerCase();

  if (cmd == "reset") ESP.restart();
  else if (cmd == "beep") beepBuzzer(200);
}
