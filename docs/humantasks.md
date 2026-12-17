# Forest Fire Guardian — Human Tasks & Hardware Setup Guide

Now that the entire software stack (Phases 0–10) is complete and you have the **ESP32-CAM** (with its USB connector/programmer) and **all sensors** in hand, this checklist covers every physical, account, configuration, and testing task you need to perform yourself on your **single-board ESP32-CAM + Sensors** setup.

---

## Quick Master Checklist

- [ ] **1. Set up `.env` & API Keys** (OpenWeatherMap, optional Telegram Bot, optional GEE)
- [ ] **2. Pre-download Vision Model Weights** (one-time Hugging Face cache check)
- [ ] **3. Assemble ESP32-CAM & Wire All Sensors to It** (DHT22/11, MQ-2, IR Flame)
- [ ] **4. Install Arduino IDE, ESP32 Board Package & Libraries**
- [ ] **5. Configure Wi-Fi & Laptop IP in `combined-cam-sensor-node.ino` + Open Firewall Port 8000**
- [ ] **6. Flash the ESP32-CAM & Verify Serial Monitor Output**
- [ ] **7. Start the Edge Gateway & Open the GIS Dashboard**
- [ ] **8. Run Physical Burn-In, Calibration & Controlled Fire/Smoke Tests**
- [ ] **9. Record Real-World Validation Evidence for Your FYP Thesis**

---

## Step 1: Accounts, API Keys & `.env` Configuration

1. In the project root (`C:\Users\snake\OneDrive\Desktop\FYP`), copy `.env.example` to `.env`:
   ```powershell
   copy .env.example .env
   ```
2. **OpenWeatherMap API Key (Required for live weather risk)**:
   - Sign up at [https://home.openweathermap.org/users/sign_up](https://home.openweathermap.org/users/sign_up).
   - Go to **API Keys** in your profile and generate a key (takes 10–30 minutes to activate).
   - Add it to `.env`:
     ```env
     WEATHER_API_KEY=your_actual_32_character_key
     WEATHER_LAT=33.7431
     WEATHER_LON=73.0232
     ```
3. **Telegram Bot Alerts (Optional — for instant phone alerts on `🔴 Fire Detected`)**:
   - Open Telegram and message **`@BotFather`** -> send `/newbot` -> follow prompts -> copy the **Bot Token**.
   - Message **`@userinfobot`** (or `@RawDataBot`) to get your numeric **Chat ID**.
   - Add these to `.env`:
     ```env
     TELEGRAM_BOT_TOKEN=123456789:ABCdef...
     TELEGRAM_CHAT_ID=your_numeric_chat_id
     ```
4. **Google Earth Engine (Optional)**:
   - The repository already includes the pre-computed 390-node Margalla Hills NDVI risk layer (`packages/deforestation/cache/risk_layer.json`).
   - Only if you want to pull fresh live Sentinel-2 imagery for new coordinates, register at [https://code.earthengine.google.com/](https://code.earthengine.google.com/) (Academic/Student) and run `earthengine authenticate`.

---

## Step 2: One-Time Vision Model Weights Check

Before running the live gateway with the ESP32-CAM, verify the pretrained SigLIP2 model (`prithivMLmods/Forest-Fire-Detection`, ~370 MB) is cached locally:

```powershell
py -3.13 packages/cv-inference/infer.py
```

Once this completes cleanly, the model is cached in your user profile (`~/.cache/huggingface/hub/`) and will load offline on future runs.

---

## Step 3: Hardware Assembly & Wiring (Single ESP32-CAM + All Sensors)

Because you are connecting all sensors directly to your **AI-Thinker ESP32-CAM**, we use only the **safe free GPIOs** (`GPIO 13`, `GPIO 14`, `GPIO 15`) that do **not** conflict with the OV2640 camera, PSRAM, flash LED, or boot strapping. All pins below match [combined-cam-sensor-node.ino](file:///c:/Users/snake/OneDrive/Desktop/FYP/apps/firmware/combined-cam-sensor-node/combined-cam-sensor-node.ino).

> [!CAUTION]
> **Power & Pin Safety**:
> - **Unplug USB power** before making or changing breadboard connections.
> - **Do NOT insert a microSD card** into the ESP32-CAM (`GPIO 13, 14, 15` share the SD card slot pins).
> - **Do NOT use `GPIO 12`, `GPIO 2`, `GPIO 0`, `GPIO 4`, or `GPIO 16`** for sensors (boot/flash/camera/PSRAM conflicts).
> - **MQ-2 heater requires 5V (`5V` pin on ESP32-CAM)**, while ESP32 GPIOs are **3.3V max**. In heavy smoke, MQ-2 `AOUT` can rise above `3.3V`—if you have resistors, place a voltage divider on `AOUT` (`1kΩ` between `AOUT` and `GPIO 13`, and `2kΩ` between `GPIO 13` and `GND`).

### 3.1 Seat the OV2640 Camera Ribbon Cable
1. Gently flip up the tiny black locking tab on the ESP32-CAM's CSI connector.
2. Slide the OV2640 ribbon cable in firmly with the **metallic contacts facing down toward the PCB** (blue stiffener facing up).
3. Press the black locking tab back down to lock it.
4. *(Optional)* Put a tiny piece of electrical tape on the back of the metal camera housing so it doesn't short against the SD card slot.

### 3.2 Exact Sensor Pinout Table (`combined-cam-sensor-node.ino`)

| Component | Module Pin | Connect To (ESP32-CAM) | Firmware Constant | Notes |
|---|---|---|---|---|
| **DHT22** (or DHT11) | `VCC` (`+`) | **`3.3V`** | — | Safe 3.3V logic level |
| **DHT22** (or DHT11) | `DATA` (`OUT`) | **`GPIO 14`** (`IO14`) | `PIN_DHT` | 3-pin breakout modules already have a pull-up resistor; bare 4-pin sensors need a `10kΩ` resistor between `3.3V` and `DATA` |
| **DHT22** (or DHT11) | `GND` (`-`) | **`GND`** | — | Common ground |
| **MQ-2 Gas/Smoke** | `VCC` | **`5V`** | — | Internal heater requires 5V (use `5V` pin, not `3.3V`). Leave `DOUT` unconnected |
| **MQ-2 Gas/Smoke** | `AOUT` (`AO`) | **`GPIO 13`** (`IO13`) | `PIN_MQ2_ANALOG` | Firmware briefly pauses Wi-Fi each cycle to read ADC2 cleanly |
| **MQ-2 Gas/Smoke** | `GND` | **`GND`** | — | Common ground |
| **IR Flame Sensor** | `VCC` | **`3.3V`** | — | Powered at 3.3V so output stays $\le 3.3\text{V}$ |
| **IR Flame Sensor** | `DOUT` (`DO`) | **`GPIO 15`** (`IO15`) | `PIN_FLAME_DIGITAL` | Active `LOW` when IR flame is detected. Leave `AOUT` unconnected |
| **IR Flame Sensor** | `GND` | **`GND`** | — | Common ground |

### 3.3 Visual Wiring Summary

```
                      AI-Thinker ESP32-CAM
                 +----------------------------+
  DHT22 DATA --->| GPIO 14               5V   |---> MQ-2 VCC (5V)
  Flame DOUT --->| GPIO 15               3.3V |---> DHT22 VCC, Flame VCC
  MQ-2 AOUT  --->| GPIO 13 (ADC2)        GND  |<--- All Sensor GNDs (Common Ground)
                 +----------------------------+
```

> [!TIP]
> **Using a DHT11 instead of DHT22?**
> If you bought a blue **DHT11** instead of a white **DHT22**, change line 46 of `apps/firmware/combined-cam-sensor-node/combined-cam-sensor-node.ino` from:
> `#define DHT_TYPE DHT22` to `#define DHT_TYPE DHT11`.

### 3.4 Connect the USB Programmer / Connector
- **If using an ESP32-CAM-MB USB Shield**:
  1. Snap the ESP32-CAM onto the USB shield (or plug both into a breadboard if the shield covers the pins—use female-to-male jumpers if needed to reach `IO13`, `IO14`, `IO15`, `5V`, `3.3V`, `GND`).
  2. Plug a data-capable Micro-USB cable into your PC.
- **If using an FTDI USB-to-TTL Adapter**:
  1. Set the FTDI voltage jumper to **5V**.
  2. Wire: FTDI `VCC (5V)` -> `5V`, `GND` -> `GND`, `TX` -> `U0R (GPIO 3)`, `RX` -> `U0T (GPIO 1)`.
  3. **Flashing Mode**: Connect **`GPIO 0` to `GND`** before plugging into USB. After upload completes, **remove `GPIO 0 -> GND`** and press **RST**.

> [!WARNING]
> **Avoid Brownout Resets**: If the Serial Monitor prints `Brownout detector was triggered`, your USB port or jumper wire is dropping voltage (especially with the MQ-2 heater + Wi-Fi + camera). Use a short, thick USB cable or a powered 5V 2A USB hub/adapter.

---

## Step 5: Arduino IDE & Library Installation

1. Install **[Arduino IDE 2.x](https://www.arduino.cc/en/software)** (or PlatformIO in VS Code).
2. Install USB-to-UART drivers if your PC doesn't detect a COM port:
   - **CP2102** or **CH340** drivers (depending on the black/square chip near the USB port).
3. **Add ESP32 Board Support** in Arduino IDE:
   - Go to **File -> Preferences -> Additional Boards Manager URLs** and add:
     `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
   - Go to **Tools -> Board -> Boards Manager**, search **`esp32`** by *Espressif Systems*, and install it.
4. **Install Required Libraries** (**Tools -> Manage Libraries**):
   - **`DHT sensor library`** by Adafruit
   - **`Adafruit Unified Sensor`**
   - **`ArduinoJson`** (v7.x recommended — `JsonDocument doc;` in `sensor-node.ino` uses v7 syntax)

---

## Step 6: Configure Wi-Fi, Gateway IP & Windows Firewall

1. **Find your PC's local IPv4 address**:
   - Open PowerShell / Command Prompt and run:
     ```powershell
     ipconfig
     ```
   - Look under your active **Wi-Fi** adapter for `IPv4 Address` (for example, `192.168.1.100` or `192.168.43.xxx` if using a mobile hotspot).
   - *Both your PC, the ESP32 Dev Board, and the ESP32-CAM must be on the exact same 2.4 GHz Wi-Fi network.* (ESP32 does **not** support 5 GHz Wi-Fi).

2. **Open [combined-cam-sensor-node.ino](file:///c:/Users/snake/OneDrive/Desktop/FYP/apps/firmware/combined-cam-sensor-node/combined-cam-sensor-node.ino) (lines 30–35)** and update your Wi-Fi and Gateway IP:
   ```cpp
   const char* WIFI_SSID     = "YOUR_2.4GHZ_WIFI_SSID";
   const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
   const char* GATEWAY_HOST  = "YOUR_LAPTOP_IPV4"; // e.g. "192.168.1.100"
   const int   GATEWAY_PORT  = 8000;
   ```

3. **Allow Port 8000 in Windows Firewall**:
   - When you first start `uvicorn --host 0.0.0.0 --port 8000`, Windows Defender Firewall may pop up—click **Allow access** (check both Private and Public if using a hotspot).
   - Or run this in an **Administrator PowerShell** so the ESP32-CAM isn't blocked:
     ```powershell
     New-NetFirewallRule -DisplayName "FYP Edge Gateway 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
     ```

---

## Step 7: Flash the ESP32-CAM

1. Open [combined-cam-sensor-node.ino](file:///c:/Users/snake/OneDrive/Desktop/FYP/apps/firmware/combined-cam-sensor-node/combined-cam-sensor-node.ino) in Arduino IDE.
2. Select **Board**: `AI Thinker ESP32-CAM`.
3. Set **Partition Scheme**: `Huge APP (3MB No OTA/1MB SPIFFS)` (if available).
4. Select the **COM Port** and click **Upload**.
   - *(If using an ESP32-CAM-MB shield and it sticks on `Connecting........`, hold the `IO0` button on the shield, tap `RST`, then release `IO0`.)*
5. *(FTDI users)* Disconnect `GPIO 0` from `GND` and press **RST**.
6. Open **Serial Monitor** at **`115200` baud** and verify:
   - `[Camera] OV2640 initialized successfully.`
   - `[WiFi] Connected! IP: ...`
   - `[Readings] Temp: ... | RH: ... | MQ2 Raw: ... | Flame: ...`

---

## Step 8: Start the Edge Gateway & Live Dashboard

1. Open a terminal in `C:\Users\snake\OneDrive\Desktop\FYP` and start the FastAPI Edge Gateway:
   ```powershell
   py -3.13 -m uvicorn apps.edge-gateway.ingest.server:app --host 0.0.0.0 --port 8000
   ```
2. Open your browser to:
   - **`http://localhost:8000/`** (or **`http://localhost:8000/dashboard`**)
3. Watch the Serial Monitor on the ESP32-CAM every 10 seconds:
   - `[Sensor HTTP] POST 200 OK`
   - `[Camera HTTP] POST 200 OK`
4. On the dashboard, confirm:
   - Live temperature, humidity, and gas/smoke values update.
   - The ESP32-CAM thumbnail updates with real camera frames.
   - The WebSocket badge shows **Connected**.

---

## Step 9: Physical Burn-In, Calibration & Controlled Tests

1. **MQ-2 Sensor Burn-In & Warm-Up**:
   - A brand-new MQ-2 sensor needs **3–5 minutes** of powered warm-up per session (and ideally a few hours of initial burn-in) for its baseline `gas_ppm` reading to settle.
   - Observe the baseline clean-air ppm in your room and note it down.

2. **Adjust IR Flame Sensor Sensitivity**:
   - Point a lighter flame ~30 cm away from the IR flame sensor.
   - If the sensor's onboard detection LED doesn't turn on (or stays stuck on under room lights), turn the **blue potentiometer screw** with a small screwdriver until it triggers cleanly only when a flame is present.

3. **Run Controlled Validation Tests (Safely!)**:
   - **Test 1 — Baseline (Safe)**: Leave both nodes in normal room conditions for 5 minutes. Verify tier stays `🟢 Safe`.
   - **Test 2 — Smoke Test (Warning / High Risk)**: Safely blow out a match or hold an incense stick near the MQ-2 sensor (and in camera view). Verify `gas_ppm` and `smoke_ppm` spike on the Chart.js graph.
   - **Test 3 — Flame Test (Fire Detected)**: Safely hold a lighter 30–50 cm in front of both the IR flame sensor and ESP32-CAM. Verify the dashboard switches to `🔴 Fire Detected`, logs an incident in the Emergency Incident Log, and sends a Telegram alert (if configured).

---

## Step 10: Collect Real Hardware Evidence for Your FYP Thesis

1. **Preserve Real Telemetry Logs**:
   - The gateway automatically saves real hardware readings to:
     - `data/telemetry.db` (SQLite database)
     - `data/raw/sensor_telemetry.jsonl` (JSON lines log)
     - `data/raw/camera_frames/ESP32_CAM_NODE_01_latest.jpg` (latest captured frame)
2. **Take Photos & Screenshots**:
   - Photo of your wired breadboard + ESP32-CAM hardware setup.
   - Screenshots of the GIS Dashboard showing `🟢 Safe` baseline vs `🔴 Fire Detected` during your controlled lighter/smoke test.
3. **Include in Final Report**:
   - Combine your real hardware test results with the automated benchmark metrics in [validation_benchmark_report.md](file:///c:/Users/snake/OneDrive/Desktop/FYP/docs/validation_benchmark_report.md) for your final thesis defense.
