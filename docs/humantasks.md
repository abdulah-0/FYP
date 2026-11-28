# Forest Fire Guardian — Comprehensive Guide for Human Tasks, Hardware Requirements, & System Roadmap

This document serves as the master guide for all manual tasks that an AI coding agent cannot perform, the minimum hardware required to build a working prototype on a student budget, an audit of remaining features, and technical improvements for Semester 2.

---

## 1. Complete Human Tasks Checklist (`What You Must Do Yourself`)

An AI coding assistant can write the firmware, algorithms, server endpoints, and dashboard logic, but it cannot touch physical hardware, navigate human accounts, or conduct physical experiments. Below is the comprehensive step-by-step manual guide.

---

### Phase A: Accounts, API Keys & Cloud Services Setup

#### 1. OpenWeatherMap API Key (Weather Spread Modality)
- **Why**: The edge gateway needs live meteorological data (temperature, wind speed, relative humidity, rain precipitation) to compute the ambient fire propagation threat.
- **Steps**:
  1. Go to [https://home.openweathermap.org/users/sign_up](https://home.openweathermap.org/users/sign_up) and register a free account.
  2. Navigate to **API Keys** in your profile dashboard.
  3. Generate a key (name it e.g., `FYP-Weather-Key`).
  4. Copy the 32-character key.
  5. In your project root, open `.env` (or copy `.env.example` to `.env`):
     ```env
     WEATHER_API_KEY=your_actual_32_character_api_key_here
     WEATHER_LAT=33.7431
     WEATHER_LON=73.0232
     ```
  6. *Note*: New OpenWeatherMap keys typically take 10 to 30 minutes to activate globally.

#### 2. Google Earth Engine (GEE) Account & Sentinel-2 Access (Deforestation Modality)
- **Why**: Required if you wish to pull fresh Sentinel-2 multispectral satellite imagery directly from Google Earth Engine servers rather than using the pre-cached Margalla Hills risk layer.
- **Steps**:
  1. Go to [https://code.earthengine.google.com/](https://code.earthengine.google.com/) and register with your Google account.
  2. Select **Non-commercial / Academic / Student** project.
  3. Wait for the approval confirmation email (usually instant to 24 hours).
  4. In your terminal, run:
     ```bash
     earthengine authenticate
     ```
  5. A browser window will open. Sign into your Google account, grant permission, and paste the authorization token back into the terminal.

#### 3. Hugging Face Pretrained Vision Weights Verification
- **Model**: `prithivMLmods/Forest-Fire-Detection` (SigLIP2, 92.9M params).
- **Steps**:
  1. Run the one-time verification script locally on your PC:
     ```bash
     py -3.13 packages/cv-inference/infer.py
     ```
  2. The script will automatically download the PyTorch weights (~370 MB) to your local Hugging Face cache (`~/.cache/huggingface/hub/`).
  3. If deploying to a Raspberry Pi without active field internet, copy the `~/.cache/huggingface/` directory from your PC to the Raspberry Pi's `/home/pi/.cache/` directory.

---

### Phase B: Hardware Prototyping, Wiring, & Flashing

#### 1. Tooling & Software Setup
1. **Arduino IDE or PlatformIO**:
   - Install [Arduino IDE 2.x](https://www.arduino.cc/en/software) or the **PlatformIO** extension in VS Code.
2. **USB Drivers**:
   - Install **CH340** or **CP2102** USB-to-UART bridge drivers depending on the USB chip on your ESP32 board.
3. **Board Packages**:
   - In Arduino IDE, go to `Preferences` -> `Additional Boards Manager URLs` and add:
     `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
   - In Boards Manager, search for `esp32` by Espressif Systems and install it.
4. **Required Arduino Libraries**:
   - `DHT sensor library` by Adafruit
   - `Adafruit Unified Sensor`
   - `ArduinoJson` (v6 or v7)

---

#### 2. Wiring the Sensor Node (ESP32 Dev Module)

| Component | Sensor Pin | ESP32 Pin | Notes |
|---|---|---|---|
| **DHT22** | VCC | 3.3V or 5V | Provide stable power |
| **DHT22** | DATA | **GPIO 4** | Add a 10kΩ pull-up resistor between VCC and DATA if module lacks one |
| **DHT22** | GND | GND | Common ground |
| **MQ-2** | VCC | **5V (VIN)** | **Important**: MQ-2 internal heater requires 5V to detect gas/smoke |
| **MQ-2** | AOUT (Analog) | **GPIO 34** | ADC1 pin (safe with Wi-Fi active). Use voltage divider if output > 3.3V |
| **MQ-2** | GND | GND | Common ground |
| **Flame Sensor** | VCC | 3.3V | Infrared photodiode |
| **Flame Sensor** | DOUT (Digital) | **GPIO 18** | Active LOW / HIGH threshold |
| **Flame Sensor** | AOUT (Analog) | **GPIO 35** | ADC1 pin |
| **Flame Sensor** | GND | GND | Common ground |
| **Battery Divider** | Battery Positive (+) | **GPIO 36 (VP)** | Connect through a 100kΩ / 100kΩ voltage divider |

> [!WARNING]
> **MQ-2 Preheating Requirement**: When first powering on a new MQ-2 sensor, its internal tin dioxide ($SnO_2$) heating element requires a 24-hour initial burn-in period, and at least 3-5 minutes of warm-up each time it is powered on before readings stabilize.

---

#### 3. Wiring & Flashing the Vision Node (ESP32-CAM)

ESP32-CAM modules do not have an onboard USB port. You will use either an **ESP32-CAM-MB micro-USB shield** (recommended) or an **FTDI USB-to-TTL programmer**.

##### If using FTDI USB-to-TTL:
1. Set the FTDI jumper to **5V** (the ESP32-CAM brownout detector triggers easily on 3.3V).
2. Wire FTDI to ESP32-CAM:
   - FTDI `VCC` -> ESP32-CAM `5V`
   - FTDI `GND` -> ESP32-CAM `GND`
   - FTDI `TX`  -> ESP32-CAM `U0R` (GPIO 3)
   - FTDI `RX`  -> ESP32-CAM `U0T` (GPIO 1)
3. **Flashing Mode**: Connect ESP32-CAM **`GPIO 0` to `GND`** before plugging the USB in.
4. Open `apps/firmware/cam-node/cam-node.ino` in Arduino IDE.
5. Select Board: `AI Thinker ESP32-CAM`.
6. Select Port, press the onboard **RESET button**, and click **Upload**.
7. Once upload completes, **disconnect `GPIO 0` from `GND`**, and press RESET to run the firmware.

---

#### 4. Configuring Wi-Fi & Gateway IP in Firmware
Before uploading code to the ESP32 and ESP32-CAM:
1. Open `apps/firmware/sensor-node/sensor-node.ino`.
2. Update the Wi-Fi credentials and Gateway IP address:
   ```cpp
   const char* WIFI_SSID     = "Your_WiFi_Name";        // e.g. Mobile Hotspot or Home Wi-Fi
   const char* WIFI_PASSWORD = "Your_WiFi_Password";
   const char* GATEWAY_URL   = "http://192.168.1.100:8000/api/v1/telemetry/sensor";
   ```
3. Open `apps/firmware/cam-node/cam-node.ino` and update the same Wi-Fi credentials and Gateway camera endpoint:
   ```cpp
   const char* WIFI_SSID     = "Your_WiFi_Name";
   const char* WIFI_PASSWORD = "Your_WiFi_Password";
   const char* GATEWAY_URL   = "http://192.168.1.100:8000/api/v1/telemetry/camera/frame";
   ```
*(Replace `192.168.1.100` with your laptop or Raspberry Pi's actual local IPv4 address, found via `ipconfig` on Windows or `hostname -I` on Linux).*

---

### Phase C: Edge Gateway Execution

#### Running the Gateway on Your Laptop / PC (Fastest & Free)
1. Open terminal in the project directory:
   ```bash
   py -3.13 -m uvicorn apps.edge-gateway.ingest.server:app --host 0.0.0.0 --port 8000
   ```
2. Open your browser to `http://localhost:8000/` or `http://localhost:8000/dashboard`.
3. Power on the ESP32 and ESP32-CAM. You will see live incoming telemetry and camera frames appear automatically on the dashboard!

#### Running the Gateway on a Raspberry Pi (Field Setup)
1. Flash **Raspberry Pi OS (64-bit)** onto a 32GB microSD card using the Raspberry Pi Imager.
2. Clone your GitHub repository onto the Pi:
   ```bash
   git clone https://github.com/abdulah-0/FYP.git
   cd FYP
   ```
3. Install dependencies:
   ```bash
   sudo apt update && sudo apt install -y python3-pip python3-venv
   python3 -m venv venv
   source venv/bin/activate
   pip install -r packages/ml-classifier/requirements.txt
   pip install -r packages/cv-inference/requirements.txt
   pip install -r packages/fusion-engine/requirements.txt
   pip install fastapi uvicorn requests python-dotenv pillow
   ```
4. Start the service:
   ```bash
   python3 -m uvicorn apps.edge-gateway.ingest.server:app --host 0.0.0.0 --port 8000
   ```

---

### Phase D: Physical Testing & Validation Procedures

1. **Controlled Flame Test**:
   - Bring a small lighter or match safely ~30-50 cm in front of the flame sensor and camera.
   - Observe the IR flame sensor trigger active LOW and the camera frame register flame confidence $>90\%$.
   - Confirm the fusion banner switches immediately to `🔴 Fire Detected` with an active override badge.
2. **Controlled Smoke Test**:
   - Safely blow out a match or light an incense stick near the MQ-2 sensor.
   - Observe the analog gas reading jump from baseline (~20-40 ppm) to $>200\text{ ppm}$.
   - Check the rolling historical chart in the dashboard for the corresponding spike in gas concentration.
3. **Data Recording for Thesis Evaluation**:
   - The edge gateway automatically logs all events into `data/raw/sensor_telemetry.jsonl`.
   - Keep these raw logs! You will use them in your final FYP report to calculate detection latency, false alarm rate, and classification accuracy.

---

## 2. Minimum Hardware Required for a Working Prototype

You **do not** need to spend a large budget buying solar panels, outdoor enclosures, or expensive charge controllers to build and demonstrate a prototype.

Here is the breakdown of the **Absolute Minimum Budget Prototype** vs. the **Full Field-Ready Prototype**:

```
+---------------------------------------------------------------------------------------------------+
|                               BARE MINIMUM BENCH PROTOTYPE (~$18 - $24)                            |
|                                                                                                   |
|  [DHT22 / DHT11] -----\                                                                           |
|  [MQ-2 Gas Sensor] ----+---> [ESP32 Dev Board] ----- Wi-Fi -----> [Your Existing Laptop / PC]     |
|  [IR Flame Sensor] ---/           (Powered via USB)                  (Acting as Edge Gateway      |
|                                                                      & Hosting Web Dashboard)     |
|  [OV2640 Camera] ----------> [ESP32-CAM + Shield] - Wi-Fi ------->           |                    |
|                                   (Powered via USB)                          v                    |
|                                                                    [OpenWeatherMap API]           |
+---------------------------------------------------------------------------------------------------+
```

### Table 1: Bare Minimum Prototype (Everything you need to demonstrate the FYP)

| Item | Component | Est. Quantity | Purpose | Est. Cost (USD / PKR) |
|---|---|---|---|---|
| **1** | **ESP32 Dev Module** (ESP-WROOM-32) | 1 | Microcontroller for sensor node | ~$3.50 / PKR 1,100 |
| **2** | **DHT11 or DHT22** Sensor | 1 | Ambient temperature & relative humidity | ~$1.50 / PKR 450 (DHT11) or ~$3.00 / PKR 850 (DHT22) |
| **3** | **MQ-2 Gas / Smoke Sensor Module** | 1 | Combustible gas & smoke detection | ~$1.80 / PKR 550 |
| **4** | **IR Flame Sensor Module** (760nm–1100nm) | 1 | Optical infrared flame detection | ~$0.80 / PKR 250 |
| **5** | **ESP32-CAM with OV2640 Module** | 1 | Captures camera frames for CV model | ~$5.50 / PKR 1,600 |
| **6** | **ESP32-CAM-MB USB Programmer Base Shield** | 1 | Plugs ESP32-CAM directly into USB for flashing & power | ~$1.80 / PKR 500 |
| **7** | **Solderless Breadboard (830 or 400 tie-points)** | 1 | Circuit assembly without soldering | ~$1.50 / PKR 400 |
| **8** | **Jumper Wires (Dupont Male-Female & Male-Male)** | 1 set (20 pcs) | Interconnecting sensors to ESP32 | ~$1.00 / PKR 300 |
| **9** | **Micro-USB Cables** | 2 | Powering and flashing ESP32 & ESP32-CAM from USB charger or laptop | Owned / ~$1.50 |
| **10** | **Laptop / Existing PC** | 1 | Runs Gateway Server & Dashboard (Replaces Raspberry Pi!) | Already owned ($0) |
| **TOTAL** | — | — | **Complete Functional FYP System** | **~$18 - $20 USD / ~PKR 5,500 - 6,500** |

> [!TIP]
> **Key Cost-Saving Insight**: You **do not** need to buy a Raspberry Pi 4 (which costs ~$60–$90 / PKR 20,000–30,000) for your initial defense or prototype demonstration. Your laptop runs the Python FastAPI gateway, SigLIP2 vision classifier, fusion engine, and dashboard significantly faster than a Raspberry Pi!

---

### Table 2: Optional Field Hardware (Only if outdoor deployment is required)

| Component | Purpose | When to Buy |
|---|---|---|
| **Raspberry Pi 3B+ / 4B** | Standalone edge gateway in the field | Only if you must show an isolated field gateway box without a laptop |
| **5W – 10W Solar Panel (6V / 12V)** | Outdoor battery harvesting | Only if outdoor solar endurance testing is required |
| **LiFePO4 Solar Charge Controller** (e.g. CN3809 / TP5000) | Charging LiFePO4 cells safely | Required only if using solar panel |
| **3.2V 32700 or 18650 LiFePO4 Battery** | Safe, long-life, thermally stable power | Required only for off-grid outdoor node |
| **IP65 Weatherproof Junction Box** | Housing sensors and electronics in rain | Final prototype packaging |

---

## 3. Implementation Status Audit: What is Completed vs. Left to Implement

### Completed System Capabilities (Phases 0 – 7)

```
[Completed Monorepo Architecture]
   ├── [apps/firmware/sensor-node]    -> ESP32 C++ DHT22, MQ-2, Flame Sensor, Battery ADC
   ├── [apps/firmware/cam-node]       -> ESP32-CAM C++ OV2640 JPEG Capture
   ├── [packages/ml-classifier]       -> Random Forest Classifier (89.8% Acc, 0.898 F1, 100% Fire Precision)
   ├── [packages/cv-inference]        -> SigLIP2 Forest Fire Classifier Wrapper & Heuristic Fallback
   ├── [packages/deforestation]       -> Sentinel-2 NDVI Computation & 390-cell Margalla Hills Cache
   ├── [apps/edge-gateway/fusion]     -> WeatherRiskService (OpenWeatherMap + FWI Index) + GatewayFusionManager
   ├── [packages/fusion-engine]       -> MultiModalFusionEngine (40% Sensor, 30% Vision, 20% Weather, 10% Deforest)
   ├── [apps/edge-gateway/ingest]     -> FastAPI Ingest Server (REST endpoints, history logging, static SPA mount)
   └── [apps/dashboard]               -> Single-Page Dashboard (Tailwind CSS, Chart.js trends, live simulation)
```

All **23 unit & integration tests** across all 5 test suites are passing.

---

### Features Remaining to be Implemented (Semester 2 Scope)

Based on `docs/implementation-plan.md`, the following tasks are scheduled for Semester 2:

| Phase | Milestone | Description | Priority |
|---|---|---|---|
| **Phase 8** | **Adaptive Fusion Weight Calibration** | Load fusion weights dynamically from external config; sweep weights across labeled validation data; implement environmental weight adaptation (e.g., downweight camera at night/fog, upweight sensors). | High |
| **Phase 9** | **GIS Interactive Map & Remote Alerts** | Integrate interactive Leaflet.js / OpenStreetMap map on dashboard displaying node GPS position, danger perimeter, and NDVI satellite polygons. Add SMS / WhatsApp / Telegram alert dispatcher on `🔴 Fire Detected`. | High |
| **Phase 10** | **Academic Validation, Benchmarking & Report** | Compute confusion matrix, ROC curves, and false-alarm rejection metrics on real test data. Benchmark inference latency on edge hardware. Final thesis documentation. | High |

---

## 4. Suggested Architectural & Technical Improvements

To make your Final Year Project stand out and score high marks during thesis defense, consider the following technical improvements:

### 1. Vision Model Quantization for Edge Hardware (ONNX / OpenVINO / TFLite)
- **Current State**: `packages/cv-inference/infer.py` loads the full SigLIP2 PyTorch model (~370MB weights, FP32). While fast on a PC, running PyTorch on an ARM-based Raspberry Pi CPU takes 2–4 seconds per frame.
- **Improvement**: Export the SigLIP2 model or fine-tuned MobileNetV3 to **ONNX Runtime (INT8)** or **OpenVINO**.
- **Impact**: Cuts frame inference latency to $<150\text{ ms}$ on Raspberry Pi with 75% memory reduction.

### 2. Time-of-Day Adaptive Multi-Modal Fusion
- **Current State**: Fixed weights ($0.40 \times S + 0.30 \times V + 0.20 \times W + 0.10 \times D$).
- **Improvement**: Add context-aware dynamic reweighting:
  - **Night Mode (6 PM – 6 AM)**: Optical camera cannot see smoke in the dark. Automatically adjust weights to:
    $$\text{Night Confidence} = (0.60 \times S_{\text{sensor}}) + (0.10 \times S_{\text{vision}}) + (0.20 \times S_{\text{weather}}) + (0.10 \times S_{\text{deforestation}})$$
  - **Heavy Rain Conditions**: If Weather API detects $>5\text{ mm}$ rain, automatically suppress false smoke alerts triggered by fog or mist.
- **Impact**: Demonstrates advanced cognitive intelligence to external FYP examiners.

### 3. Instant Push Alerts (Telegram Bot / WhatsApp API)
- **Current State**: The dashboard alerts whoever has the web page open.
- **Improvement**: Add a lightweight webhook in `server.py` that dispatches a Telegram message with the photo snapshot directly to forest rangers' phones whenever `🔴 Fire Detected` triggers:
  ```python
  def send_telegram_alert(photo_path, risk_data):
      # Sends immediate image + coordinates to Telegram Bot
  ```
- **Impact**: Provides practical real-world utility for emergency response teams.

### 4. WebSocket Streaming instead of HTTP Polling
- **Current State**: Dashboard polls `GET /api/v1/telemetry/latest` every 2 seconds.
- **Improvement**: Upgrade `server.py` with FastAPI WebSocket endpoint `/ws/telemetry` to push new sensor readings to the frontend the millisecond they arrive from the ESP32.
- **Impact**: Eliminates network polling overhead and reduces browser latency to near-zero.

### 5. SQLite / DuckDB Historical Telemetry Store
- **Current State**: Logs saved to flat JSONL file `data/raw/sensor_telemetry.jsonl`.
- **Improvement**: Store telemetry snapshots in a lightweight SQLite database (`telemetry.db`) with timestamp indexing.
- **Impact**: Enables historical date-range filtering, 24-hour peak temperature analytics, and report exports directly from the dashboard.
