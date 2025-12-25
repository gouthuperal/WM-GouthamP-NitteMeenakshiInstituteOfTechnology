#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <ArduinoJson.h>

const char* ssid = "gouthamsSSID";
const char* password = "goutham";

const char* mqtt_server = "broker.hivemq.com";  
const char* mqtt_user = ""; 
const char* mqtt_password = "";

const char* BIN_ID = "MG_001";
const char* ZONE = "MG_Residential";
const float BIN_HEIGHT = 100.0;  
const float BIN_LAT = 17.4485;
const float BIN_LON = 78.3908;

#define TRIG_PIN 5
#define ECHO_PIN 18
#define DHT_PIN 4
#define DHT_TYPE DHT22
#define BATTERY_PIN 34  

#define SLEEP_INTERVAL 30  
#define uS_TO_S_FACTOR 1000000ULL
#define SLEEP_TIME (SLEEP_INTERVAL * 60 * uS_TO_S_FACTOR)

#define CRITICAL_FILL 85.0
#define WARNING_FILL 70.0
#define LOW_BATTERY 20.0

WiFiClient espClient;
PubSubClient mqttClient(espClient);
DHT dht(DHT_PIN, DHT_TYPE);

RTC_DATA_ATTR int bootCount = 0;
RTC_DATA_ATTR float lastFillLevel = 0;

void setupWiFi();
void reconnectMQTT();
float readDistance();
float calculateFillLevel(float distance);
float readBatteryVoltage();
float readBatteryPercentage();
String createJSONPayload(float fillLevel, float temperature, float humidity, float battery);
void publishData(String payload);
void enterDeepSleep();
void blinkLED(int times, int delayMs);

void setup() {
  Serial.begin(115200);
  delay(1000);
  
  bootCount++;
  Serial.println("\n" + String("=").repeat(50));
  Serial.println(" Smart Waste Bin Monitor - Boot #" + String(bootCount));
  Serial.println(String("=").repeat(50));
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  dht.begin();
  setupWiFi();
  mqttClient.setServer(mqtt_server, 1883);
  reconnectMQTT();
  
  Serial.println("\n📊 Reading Sensors...");
  
  float distance = readDistance();
  float fillLevel = calculateFillLevel(distance);
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();
  float batteryPercent = readBatteryPercentage();
  
  Serial.println("  Distance: " + String(distance, 2) + " cm");
  Serial.println("  Fill Level: " + String(fillLevel, 2) + " %");
  Serial.println("  Temperature: " + String(temperature, 1) + " °C");
  Serial.println("  Humidity: " + String(humidity, 1) + " %");
  Serial.println("  Battery: " + String(batteryPercent, 1) + " %");
  
  if (isnan(distance) || distance < 0 || distance > BIN_HEIGHT * 2) {
    Serial.println("⚠️  WARNING: Sensor reading anomaly detected!");
  }
  
  String payload = createJSONPayload(fillLevel, temperature, humidity, batteryPercent);
  publishData(payload);
  
  if (fillLevel >= CRITICAL_FILL) {
    blinkLED(5, 200);  
  } else if (fillLevel >= WARNING_FILL) {
    blinkLED(3, 500);  
  } else {
    blinkLED(1, 1000); 
  }
  
  lastFillLevel = fillLevel;
  
  Serial.println("\n💤 Entering deep sleep for " + String(SLEEP_INTERVAL) + " minutes...");
  delay(100);
  enterDeepSleep();
}

void loop() {
}

void setupWiFi() {
  Serial.println("\n📡 Connecting to WiFi...");
  Serial.print("  SSID: ");
  Serial.println(ssid);
  
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n✓ WiFi Connected");
    Serial.print("  IP: ");
    Serial.println(WiFi.localIP());
    Serial.print("  RSSI: ");
    Serial.print(WiFi.RSSI());
    Serial.println(" dBm");
  } else {
    Serial.println("\n✗ WiFi Connection Failed!");
  }
}

void reconnectMQTT() {
  Serial.println("\n📨 Connecting to MQTT Broker...");
  Serial.print("  Server: ");
  Serial.println(mqtt_server);
  
  int attempts = 0;
  while (!mqttClient.connected() && attempts < 5) {
    String clientId = "ESP32_" + String(BIN_ID);
    
    if (mqttClient.connect(clientId.c_str(), mqtt_user, mqtt_password)) {
      Serial.println("✓ MQTT Connected");
      break;
    } else {
      Serial.print("✗ MQTT Connection Failed, rc=");
      Serial.println(mqttClient.state());
      delay(2000);
      attempts++;
    }
  }
}

float readDistance() {
  const int NUM_READINGS = 5;
  float readings[NUM_READINGS];
  
  for (int i = 0; i < NUM_READINGS; i++) {
    digitalWrite(TRIG_PIN, LOW);
    delayMicroseconds(2);
    digitalWrite(TRIG_PIN, HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);
    
    long duration = pulseIn(ECHO_PIN, HIGH, 30000);  
    readings[i] = duration * 0.034 / 2;  
    
    delay(50);  
  }
  
  for (int i = 0; i < NUM_READINGS - 1; i++) {
    for (int j = i + 1; j < NUM_READINGS; j++) {
      if (readings[i] > readings[j]) {
        float temp = readings[i];
        readings[i] = readings[j];
        readings[j] = temp;
      }
    }
  }
  
  return readings[NUM_READINGS / 2];  
}

float calculateFillLevel(float distance) {
  if (distance <= 0 || distance > BIN_HEIGHT) {
    return 0;  
  }
  
  float fillLevel = ((BIN_HEIGHT - distance) / BIN_HEIGHT) * 100.0;
  return constrain(fillLevel, 0, 100);
}

float readBatteryVoltage() {
  int adcValue = analogRead(BATTERY_PIN);
  float voltage = (adcValue / 4095.0) * 3.3 * 2.0;
  return voltage;
}

float readBatteryPercentage() {
  float voltage = readBatteryVoltage();
  const float MIN_VOLTAGE = 3.0;
  const float MAX_VOLTAGE = 4.2;
  
  float percentage = ((voltage - MIN_VOLTAGE) / (MAX_VOLTAGE - MIN_VOLTAGE)) * 100.0;
  return constrain(percentage, 0, 100);
}

String createJSONPayload(float fillLevel, float temperature, float humidity, float battery) {
  StaticJsonDocument<512> doc;
  
  doc["bin_id"] = BIN_ID;
  doc["zone"] = ZONE;
  
  JsonObject location = doc.createNestedObject("location");
  location["lat"] = BIN_LAT;
  location["lon"] = BIN_LON;
  
  doc["fill_level"] = round(fillLevel * 100) / 100.0;
  doc["temperature"] = round(temperature * 10) / 10.0;
  doc["humidity"] = round(humidity * 10) / 10.0;
  doc["battery"] = round(battery * 10) / 10.0;
  doc["boot_count"] = bootCount;
  doc["rssi"] = WiFi.RSSI();
  
  doc["timestamp"] = millis() / 1000;
  
  if (fillLevel >= CRITICAL_FILL) {
    doc["alert"] = "critical_full";
  } else if (fillLevel >= WARNING_FILL) {
    doc["alert"] = "warning_high";
  }
  
  if (battery < LOW_BATTERY) {
    doc["alert"] = "low_battery";
  }
  
  doc["status"] = "active";
  
  String output;
  serializeJson(doc, output);
  return output;
}

void publishData(String payload) {
  String topic = "smartcity/waste/bins/" + String(ZONE) + "/" + String(BIN_ID);
  
  Serial.println("\n📤 Publishing to MQTT...");
  Serial.println("  Topic: " + topic);
  Serial.println("  Payload: " + payload);
  
  if (mqttClient.connected()) {
    bool success = mqttClient.publish(topic.c_str(), payload.c_str(), true);  
    
    if (success) {
      Serial.println("✓ Data published successfully");
    } else {
      Serial.println("✗ Publish failed");
    }
  } else {
    Serial.println("✗ MQTT not connected");
  }
  
  delay(100);
}

void enterDeepSleep() {
  mqttClient.disconnect();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  
  esp_sleep_enable_timer_wakeup(SLEEP_TIME);
  
  Serial.flush();
  esp_deep_sleep_start();
}

void blinkLED(int times, int delayMs) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_BUILTIN, HIGH);
    delay(delayMs);
    digitalWrite(LED_BUILTIN, LOW);
    delay(delayMs);
  }
}

unsigned long getAdaptiveSleepTime(float fillLevel) {
  if (fillLevel >= CRITICAL_FILL) {
    return 10 * 60 * uS_TO_S_FACTOR;
  } else if (fillLevel >= WARNING_FILL) {
    return 15 * 60 * uS_TO_S_FACTOR;
  } else if (fillLevel >= 50.0) {
    return 30 * 60 * uS_TO_S_FACTOR;
  } else {
    return 60 * 60 * uS_TO_S_FACTOR;
  }
}