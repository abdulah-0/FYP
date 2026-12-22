/*
 * Forest Fire Guardian - ESP32-CAM Board (Sensors-Only Firmware)
 *
 * Runs ONLY the environmental sensors on an AI-Thinker ESP32-CAM board
 * (all camera code removed) and POSTs JSON telemetry to the Raspberry Pi
 * Edge Gateway (/api/v1/telemetry/sensor).
 *
 * Safe Free GPIO Mapping (SD card unused):
 *   - DHT11 / DHT22 (DATA) : GPIO 14
 *   - IR Flame Sensor (DO) : GPIO 15  (Active LOW when flame detected)
 *   - MQ-2 Gas/Smoke (AO)  : GPIO 13  (ADC2_CH4 - sampled during brief Wi-Fi pause)
 *
 * Board: AI-Thinker ESP32-CAM
 * Framework: Arduino / PlatformIO
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// ================= USER CONFIGURATION =================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";      // Must be 2.4 GHz Wi-Fi
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Edge Gateway IP (your Raspberry Pi `hostname -I` IPv4 address)
const char* GATEWAY_HOST  = "192.168.137.24";
const int   GATEWAY_PORT  = 8000;
const char* SENSOR_PATH   = "/api/v1/telemetry/sensor";

const char* NODE_ID       = "ESP32_SENSOR_NODE_01";
const float NODE_LAT      = 33.7431; // Margalla Hills Reserve Test Coordinates
const float NODE_LON      = 73.0232;

// Sampling & upload interval (milliseconds)
const unsigned long CYCLE_INTERVAL_MS = 5000; // 5 seconds
// ======================================================

// Sensor Pin Definitions (Free non-strapping-conflict GPIOs on ESP32-CAM)
#define PIN_DHT           14
#define DHT_TYPE          DHT11   // Change to DHT22 if using the white DHT22 module
#define PIN_FLAME_DIGITAL 15
#define PIN_MQ2_ANALOG    13      // ADC2_CH4 (sampled during brief Wi-Fi pause)

#define FLASH_LED_PIN      4
#define STATUS_LED_PIN    33

DHT dht(PIN_DHT, DHT_TYPE);

unsigned long lastCycleTime = 0;
unsigned long messageSeqNumber = 0;

bool connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return true;

  Serial.printf("[WiFi] Connecting to %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int retries = 0;
  while (WiFi.status() != WL_CONNECTED && retries < 25) {
    delay(400);
    Serial.print(".");
    retries++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("\n[WiFi] Connected! IP: %s\n", WiFi.localIP().toString().c_str());
    digitalWrite(STATUS_LED_PIN, LOW); // Active LOW on ESP32-CAM
    return true;
  } else {
    Serial.println("\n[WiFi] Connection timeout.");
    digitalWrite(STATUS_LED_PIN, HIGH);
    return false;
  }
}

int readMQ2RawWithWiFiPause() {
  // ADC2 cannot be read while Wi-Fi is active; pause Wi-Fi briefly for clean sampling
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  delay(30);

  long sum = 0;
  const int samples = 5;
  for (int i = 0; i < samples; i++) {
    sum += analogRead(PIN_MQ2_ANALOG);
    delay(5);
  }
  return (int)(sum / samples);
}

float readMQ2GasPpm(int rawAdc) {
  float voltage = (rawAdc / 4095.0) * 3.3;
  float ppm = pow(10, ((voltage - 0.4) / 0.6) + 1.2);
  return constrain(ppm, 5.0, 2000.0);
}

void sendSensorTelemetry(float temperature, float humidity, float gasPpm, float smokePpm, bool flameDetected) {
  if (WiFi.status() != WL_CONNECTED) return;

  JsonDocument doc;
  doc["node_id"]      = NODE_ID;
  doc["seq"]          = ++messageSeqNumber;
  doc["timestamp_ms"] = millis();
  doc["latitude"]     = NODE_LAT;
  doc["longitude"]    = NODE_LON;

  JsonObject telemetry = doc["telemetry"].to<JsonObject>();
  telemetry["temperature_c"]    = round(temperature * 10.0) / 10.0;
  telemetry["humidity_percent"] = round(humidity * 10.0) / 10.0;
  telemetry["gas_ppm"]          = round(gasPpm * 10.0) / 10.0;
  telemetry["smoke_ppm"]        = round(smokePpm * 10.0) / 10.0;
  telemetry["flame_detected"]   = flameDetected;
  telemetry["raw_flame_adc"]    = flameDetected ? 400 : 4095;

  JsonObject power = doc["power"].to<JsonObject>();
  power["battery_voltage_v"] = 3.40;
  power["battery_percent"]   = 100;
  power["solar_charging"]    = false;

  String payloadStr;
  serializeJson(doc, payloadStr);

  HTTPClient http;
  String url = String("http://") + GATEWAY_HOST + ":" + GATEWAY_PORT + SENSOR_PATH;
  Serial.printf("[Sensor HTTP] POST -> %s\n", url.c_str());
  http.setTimeout(5000);
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  int httpCode = http.POST(payloadStr);
  if (httpCode > 0) {
    Serial.printf("[Sensor HTTP] POST %d OK\n", httpCode);
  } else {
    Serial.printf("[Sensor HTTP] POST failed: %s\n", http.errorToString(httpCode).c_str());
  }
  http.end();
}

void runCycle() {
  // 1. Read digital sensors (DHT + Flame DOUT)
  float temperature = dht.readTemperature();
  float humidity    = dht.readHumidity();
  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("[DHT] Warning: Failed to read from DHT sensor! Using fallback.");
    temperature = 25.0;
    humidity    = 50.0;
  }

  bool flameDetected = (digitalRead(PIN_FLAME_DIGITAL) == LOW);

  // 2. Briefly pause Wi-Fi to read MQ-2 analog value on ADC2 (GPIO 13)
  int rawMq2 = readMQ2RawWithWiFiPause();
  float gasPpm = readMQ2GasPpm(rawMq2);
  float smokePpm = gasPpm * 0.75;

  Serial.printf(
    "[Readings] Temp: %.1f C | RH: %.1f %% | MQ2 Raw: %d (%.1f ppm) | Flame: %s\n",
    temperature, humidity, rawMq2, gasPpm, flameDetected ? "YES" : "NO"
  );

  // 3. Reconnect Wi-Fi and transmit sensor JSON
  if (connectWiFi()) {
    sendSensorTelemetry(temperature, humidity, gasPpm, smokePpm, flameDetected);
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n=== Forest Fire Guardian: ESP32-CAM Board (Sensors Only) ===");

  pinMode(STATUS_LED_PIN, OUTPUT);
  pinMode(FLASH_LED_PIN, OUTPUT);
  digitalWrite(FLASH_LED_PIN, LOW);
  digitalWrite(STATUS_LED_PIN, HIGH);

  pinMode(PIN_FLAME_DIGITAL, INPUT);
  pinMode(PIN_MQ2_ANALOG, INPUT);
  analogReadResolution(12);

  dht.begin();
  connectWiFi();

  lastCycleTime = millis() - CYCLE_INTERVAL_MS; // Run first sensor cycle immediately
}

void loop() {
  unsigned long currentMillis = millis();
  if (currentMillis - lastCycleTime >= CYCLE_INTERVAL_MS) {
    lastCycleTime = currentMillis;
    runCycle();
  }
  delay(50);
}
