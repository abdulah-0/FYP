/*
 * Forest Fire Guardian - Combined ESP32-CAM + Sensor Node Firmware
 *
 * Runs BOTH the OV2640 camera stream AND all environmental sensors on a SINGLE
 * AI-Thinker ESP32-CAM board (no separate ESP32 Dev Board required).
 *
 * Safe Free GPIO Mapping (SD card unused, PSRAM & Camera pins untouched):
 *   - DHT22 / DHT11 (DATA) : GPIO 14
 *   - IR Flame Sensor (DO) : GPIO 15  (Active LOW when flame detected)
 *   - MQ-2 Gas/Smoke (AO)  : GPIO 13  (ADC2_CH4 - sampled while Wi-Fi is briefly paused)
 *
 * Note on ADC2 + Wi-Fi:
 *   All free GPIOs on the ESP32-CAM belong to ADC2 because the camera uses ADC1.
 *   On ESP32, analogRead() on ADC2 cannot run while Wi-Fi is active. Therefore,
 *   each cycle briefly pauses Wi-Fi, samples MQ-2 analog voltage on GPIO 13,
 *   reconnects Wi-Fi, and POSTs both sensor JSON and camera JPEG to the Edge Gateway.
 *
 * Board: AI-Thinker ESP32-CAM
 * Framework: Arduino / PlatformIO
 */

#include "esp_camera.h"
#include <WiFi.h>
#include <WebServer.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <DHT.h>

// ================= USER CONFIGURATION =================
const char* WIFI_SSID     = "abdullah khalid";      // Must be 2.4 GHz Wi-Fi
const char* WIFI_PASSWORD = "ak19112004";

// Edge Gateway IP (your Laptop / Raspberry Pi IPv4 address)
const char* GATEWAY_HOST  = "192.168.137.1";
const int   GATEWAY_PORT  = 8000;
const char* SENSOR_PATH   = "/api/v1/telemetry/sensor";
const char* CAMERA_PATH   = "/api/v1/telemetry/camera/frame";

const char* NODE_ID       = "ESP32_CAM_COMBINED_01";
const float NODE_LAT      = 33.7431; // Margalla Hills Reserve Test Coordinates
const float NODE_LON      = 73.0232;

// Cycle interval (milliseconds) between sensor + camera transmissions
const unsigned long CYCLE_INTERVAL_MS = 10000; // 10 seconds
// ======================================================

// Sensor Pin Definitions (Free non-camera, non-strapping-conflict GPIOs)
#define PIN_DHT           14
#define DHT_TYPE DHT11  // Change to DHT11 if you have the blue DHT11 module
#define PIN_FLAME_DIGITAL 15
#define PIN_MQ2_ANALOG    13      // ADC2_CH4 (sampled during brief Wi-Fi pause)

// AI-Thinker ESP32-CAM Camera Pin Mapping (DO NOT CHANGE)
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

#define FLASH_LED_PIN      4
#define STATUS_LED_PIN    33

DHT dht(PIN_DHT, DHT_TYPE);
WebServer camServer(80);

unsigned long lastCycleTime = 0;
unsigned long messageSeqNumber = 0;
unsigned long frameCount = 0;

bool cameraReady = false;

bool initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0       = Y2_GPIO_NUM;
  config.pin_d1       = Y3_GPIO_NUM;
  config.pin_d2       = Y4_GPIO_NUM;
  config.pin_d3       = Y5_GPIO_NUM;
  config.pin_d4       = Y6_GPIO_NUM;
  config.pin_d5       = Y7_GPIO_NUM;
  config.pin_d6       = Y8_GPIO_NUM;
  config.pin_d7       = Y9_GPIO_NUM;
  config.pin_xclk     = XCLK_GPIO_NUM;
  config.pin_pclk     = PCLK_GPIO_NUM;
  config.pin_vsync    = VSYNC_GPIO_NUM;
  config.pin_href     = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn     = PWDN_GPIO_NUM;
  config.pin_reset    = RESET_GPIO_NUM;
  config.xclk_freq_hz = 10000000; // 10 MHz stable clock
  config.pixel_format = PIXFORMAT_JPEG;

  if (psramFound()) {
    config.frame_size   = FRAMESIZE_QVGA; // 320x240
    config.jpeg_quality = 15;             // 10-63 (lower = higher quality)
    config.fb_count     = 2;              // 2 buffers in PSRAM + GRAB_LATEST
    config.fb_location  = CAMERA_FB_IN_PSRAM;
    config.grab_mode    = CAMERA_GRAB_LATEST;
  } else {
    config.frame_size   = FRAMESIZE_QQVGA; // 160x120 in internal DRAM
    config.jpeg_quality = 18;
    config.fb_count     = 1;
    config.fb_location  = CAMERA_FB_IN_DRAM;
    config.grab_mode    = CAMERA_GRAB_WHEN_EMPTY;
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("[Camera] Init failed with error 0x%x\n", err);
    return false;
  }

  sensor_t* s = esp_camera_sensor_get();
  if (s != NULL) {
    s->set_brightness(s, 1);
    s->set_contrast(s, 1);
    s->set_saturation(s, 0);
    s->set_special_effect(s, 0);
    s->set_whitebal(s, 1);
  }

  Serial.println("[Camera] OV2640 initialized successfully.");
  return true;
}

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
    Serial.printf("[Browser Feed] Open http://%s/ or http://%s/capture in your browser\n",
                  WiFi.localIP().toString().c_str(), WiFi.localIP().toString().c_str());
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

  // Nominal USB/5V power telemetry (no separate battery divider pin needed on ESP32-CAM)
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

void captureAndSendFrame() {
  if (!cameraReady || WiFi.status() != WL_CONNECTED) return;

  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    delay(100);
    fb = esp_camera_fb_get();
  }
  if (!fb) {
    Serial.println("[Camera] Frame capture failed!");
    return;
  }

  frameCount++;
  Serial.printf("[Camera] Frame #%lu (%u bytes) -> POSTing...\n", frameCount, fb->len);

  HTTPClient http;
  String url = String("http://") + GATEWAY_HOST + ":" + GATEWAY_PORT + CAMERA_PATH;
  Serial.printf("[Camera HTTP] POST -> %s\n", url.c_str());
  http.setTimeout(8000);
  http.begin(url);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("X-Node-ID", NODE_ID);
  http.addHeader("X-Frame-Index", String(frameCount));
  http.addHeader("X-Timestamp-Ms", String(millis()));

  int httpCode = http.POST(fb->buf, fb->len);
  if (httpCode > 0) {
    Serial.printf("[Camera HTTP] POST %d OK\n", httpCode);
  } else {
    Serial.printf("[Camera HTTP] POST failed: %s\n", http.errorToString(httpCode).c_str());
  }

  http.end();
  esp_camera_fb_return(fb);
}

void runCycle() {
  // 1. Read digital sensors (DHT22 + Flame DOUT)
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

  // 3. Reconnect Wi-Fi and transmit both sensor JSON and camera JPEG frame
  if (connectWiFi()) {
    sendSensorTelemetry(temperature, humidity, gasPpm, smokePpm, flameDetected);
    captureAndSendFrame();
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n=== Forest Fire Guardian: Combined ESP32-CAM + Sensor Node ===");

  pinMode(STATUS_LED_PIN, OUTPUT);
  pinMode(FLASH_LED_PIN, OUTPUT);
  digitalWrite(FLASH_LED_PIN, LOW);
  digitalWrite(STATUS_LED_PIN, HIGH);

  pinMode(PIN_FLAME_DIGITAL, INPUT);
  pinMode(PIN_MQ2_ANALOG, INPUT);
  analogReadResolution(12);

  dht.begin();

  Serial.printf("PSRAM Found: %s | Free Heap: %u | Free PSRAM: %u\n",
                psramFound() ? "YES" : "NO", ESP.getFreeHeap(), ESP.getFreePsram());

  cameraReady = initCamera();
  if (!cameraReady) {
    Serial.println("[Warning] Camera init failed. Continuing with Wi-Fi + sensor telemetry only.");
  }

  connectWiFi();

  // Direct browser test endpoints on ESP32-CAM IP (port 80)
  camServer.on("/", HTTP_GET, []() {
    camServer.send(200, "text/html",
      "<html><body style='background:#0f172a;color:#e2e8f0;font-family:sans-serif;text-align:center;padding:20px'>"
      "<h2>ESP32-CAM Direct Live Feed</h2>"
      "<img id='f' src='/capture' style='max-width:95%;border:2px solid #334155;border-radius:8px'/>"
      "<script>setInterval(()=>{document.getElementById('f').src='/capture?t='+Date.now();},1500);</script>"
      "</body></html>");
  });
  camServer.on("/capture", HTTP_GET, []() {
    if (!cameraReady) {
      camServer.send(503, "text/plain", "Camera not initialized");
      return;
    }
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
      camServer.send(500, "text/plain", "Camera capture failed");
      return;
    }
    camServer.sendHeader("Cache-Control", "no-store");
    camServer.send_P(200, "image/jpeg", (const char*)fb->buf, fb->len);
    esp_camera_fb_return(fb);
  });
  camServer.begin();

  lastCycleTime = millis() - CYCLE_INTERVAL_MS; // Run first sensor + camera cycle immediately
}

void loop() {
  camServer.handleClient();
  unsigned long currentMillis = millis();
  if (currentMillis - lastCycleTime >= CYCLE_INTERVAL_MS) {
    lastCycleTime = currentMillis;
    runCycle();
  }
  delay(50);
}
