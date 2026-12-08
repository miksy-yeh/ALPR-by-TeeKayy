#include <MFRC522.h>
#include <PubSubClient.h>
#include <SPI.h>
#include <WiFi.h>

const char* WIFI_SSID = "CHANGE_ME";
const char* WIFI_PASSWORD = "CHANGE_ME";

const char* MQTT_HOST = "192.168.1.13";
const uint16_t MQTT_PORT = 1883;
const char* MQTT_USERNAME = "";
const char* MQTT_PASSWORD = "";
const char* MQTT_TOPIC = "parking/entry/rfid";

constexpr uint8_t RFID_SS_PIN = 5;
constexpr uint8_t RFID_RST_PIN = 22;
constexpr uint8_t RFID_SCK_PIN = 18;
constexpr uint8_t RFID_MISO_PIN = 19;
constexpr uint8_t RFID_MOSI_PIN = 23;

constexpr unsigned long WIFI_RETRY_INTERVAL_MS = 10000;
constexpr unsigned long MQTT_RETRY_INTERVAL_MS = 5000;

WiFiClient networkClient;
PubSubClient mqttClient(networkClient);
MFRC522 rfid(RFID_SS_PIN, RFID_RST_PIN);

unsigned long lastWifiAttempt = 0;
unsigned long lastMqttAttempt = 0;

void connectMqtt() {
  String clientId = "SmartParking-";
  String macAddress = WiFi.macAddress();
  macAddress.replace(":", "");
  clientId += macAddress;

  bool connected;
  if (MQTT_USERNAME[0] != '\0') {
    connected = mqttClient.connect(clientId.c_str(), MQTT_USERNAME, MQTT_PASSWORD);
  } else {
    connected = mqttClient.connect(clientId.c_str());
  }

  if (connected) {
    Serial.printf("Connected to MQTT; publishing to %s\n", MQTT_TOPIC);
  } else {
    Serial.printf("MQTT connection failed, state=%d\n", mqttClient.state());
  }
}

void publishCardUid() {
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) {
    return;
  }

  char uid[21] = {0};
  for (byte i = 0; i < rfid.uid.size; ++i) {
    snprintf(uid + i * 2, sizeof(uid) - i * 2, "%02X", rfid.uid.uidByte[i]);
  }

  if (mqttClient.publish(MQTT_TOPIC, uid)) {
    Serial.printf("Published RFID UID: %s\n", uid);
  } else {
    Serial.printf("Failed to publish RFID UID: %s\n", uid);
  }

  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
}

void setup() {
  Serial.begin(115200);

  SPI.begin(RFID_SCK_PIN, RFID_MISO_PIN, RFID_MOSI_PIN, RFID_SS_PIN);
  rfid.PCD_Init();

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  mqttClient.setServer(MQTT_HOST, MQTT_PORT);
  Serial.println("ESP32 RFID MQTT started");
}

void loop() {
  const unsigned long now = millis();

  if (WiFi.status() != WL_CONNECTED) {
    if (now - lastWifiAttempt >= WIFI_RETRY_INTERVAL_MS) {
      lastWifiAttempt = now;
      Serial.println("Wi-Fi disconnected; reconnecting");
      WiFi.reconnect();
    }
    return;
  }

  if (!mqttClient.connected()) {
    if (now - lastMqttAttempt >= MQTT_RETRY_INTERVAL_MS) {
      lastMqttAttempt = now;
      connectMqtt();
    }
    return;
  }

  mqttClient.loop();
  publishCardUid();
}
