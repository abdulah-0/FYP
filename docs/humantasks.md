# Forest Fire Guardian — Human Tasks & Hardware Setup Guide

Now that the entire software stack (Phases 0–10) is complete and you have the **ESP32-CAM**, **ESP32 Dev Board**, and **all sensors** in hand, this checklist covers every physical, account, configuration, and testing task you need to perform yourself.

---

## Quick Master Checklist

- [ ] **1. Set up `.env` & API Keys** (OpenWeatherMap, optional Telegram Bot, optional GEE)
- [ ] **2. Pre-download Vision Model Weights** (one-time Hugging Face cache check)
- [ ] **3. Wire the Sensor Node** (ESP32 Dev Board + DHT22 + MQ-2 + IR Flame + optional Battery Divider)
- [ ] **4. Assemble & Connect the Vision Node** (ESP32-CAM + OV2640 ribbon + Programmer/Power)
- [ ] **5. Install Arduino IDE, ESP32 Board Package & Libraries**
- [ ] **6. Configure Wi-Fi & Laptop IP in Firmware + Open Firewall Port 8000**
- [ ] **7. Flash Both Boards & Verify Serial Monitor Output**
- [ ] **8. Start the Edge Gateway & Open the GIS Dashboard**
- [ ] **9. Run Physical Burn-In, Calibration & Controlled Fire/Smoke Tests**
- [ ] **10. Record Real-World Validation Evidence for Your FYP Thesis**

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

## Step 3: Hardware Wiring — Sensor Node (ESP32 Dev Module)

All pin numbers below **match the exact `#define` constants** in [sensor-node.ino](file:///c:/Users/snake/OneDrive/Desktop/FYP/apps/firmware/sensor-node/sensor-node.ino).

> [!CAUTION]
> **Power & Voltage Safety**:
> - **Unplug USB power** before making or changing breadboard connections.
> - **ESP32 GPIOs are 3.3V logic only** (not 5V tolerant).
> - **MQ-2 heater requires 5V (`VIN`)**, so power its `VCC` from the ESP32 `VIN` (5V) pin, **not** `3.3V`. In heavy smoke, the MQ-2 `AOUT` pin can rise above `3.3V`—if you have resistors, place a voltage divider on `AOUT` (e.g., `1kΩ` between `AOUT` and `GPIO 34`, and `2kΩ` between `GPIO 34` and `GND`) to cap the ADC input safely at `3.3V`.

### Exact Pinout Table (`sensor-node.ino`)

| Component | Module Pin | Connect To (ESP32 Dev Board) | Firmware Constant | Notes |
|---|---|---|---|---|
| **DHT22** (or DHT11) | `VCC` (`+`) | `3.3V` | — | Use `3.3V` for safe logic levels |
| **DHT22** (or DHT11) | `DATA` (`OUT`) | **`GPIO 4`** (`D4`) | `PIN_DHT` | 3-pin breakout modules already have a built-in pull-up resistor; if using a bare 4-pin sensor, add a `10kΩ` resistor between `VCC` and `DATA` |
| **DHT22** (or DHT11) | `GND` (`-`) | `GND` | — | Common ground |
| **MQ-2 Gas/Smoke** | `VCC` | **`VIN` (5V)** | — | Internal tin-dioxide ($SnO_2$) heater needs 5V |
| **MQ-2 Gas/Smoke** | `AOUT` (`AO`) | **`GPIO 34`** (`D34`) | `PIN_MQ2_ANALOG` | ADC1 input-only pin (works reliably alongside Wi-Fi). Leave `DOUT` unconnected |
| **MQ-2 Gas/Smoke** | `GND` | `GND` | — | Common ground |
| **IR Flame Sensor** | `VCC` | `3.3V` | — | Powered at 3.3V so digital/analog outputs stay $\le 3.3\text{V}$ |
| **IR Flame Sensor** | `DOUT` (`DO`) | **`GPIO 15`** (`D15`) | `PIN_FLAME_DIGITAL` | Active `LOW` when IR flame is detected |
| **IR Flame Sensor** | `AOUT` (`AO`) | **`GPIO 35`** (`D35`) | `PIN_FLAME_ANALOG` | ADC1 input-only pin (`< 1500` triggers flame override) |
| **IR Flame Sensor** | `GND` | `GND` | — | Common ground |
| **Battery Monitor** *(Optional)* | Divider Midpoint | **`GPIO 32`** (`D32`) | `PIN_BATTERY_ADC` | **For LiFePO4 battery**: `Battery (+)` -> `100kΩ` -> `GPIO 32` -> `100kΩ` -> `GND`. **If testing on USB without a battery**: you can leave `GPIO 32` unconnected (battery % in UI will fluctuate due to floating ADC) or tie `GPIO 32` to `3.3V` through a `10kΩ` resistor so it reports a steady reading |

### Visual Wiring Summary

```
                  ESP32 Dev Module (WROOM-32)
                 +---------------------------+
  DHT22 DATA --->| GPIO 4               VIN  |<--- MQ-2 VCC (5V)
  Flame DOUT --->| GPIO 15              3.3V |---> DHT22 VCC, Flame VCC
  MQ-2 AOUT  --->| GPIO 34 (ADC1)       GND  |<--- All Sensor GNDs (Common Ground)
  Flame AOUT --->| GPIO 35 (ADC1)            |
  Batt Div   --->| GPIO 32 (ADC1, optional)  |
                 +---------------------------+
```

> [!TIP]
> **Using a DHT11 instead of DHT22?**
> If you bought a blue **DHT11** instead of a white **DHT22**, change line 38 of `apps/firmware/sensor-node/sensor-node.ino` from:
> `#define DHT_TYPE DHT22` to `#define DHT_TYPE DHT11`.

---

## Step 4: Hardware Assembly & Flashing Setup — Vision Node (ESP32-CAM)

1. **Seat the OV2640 Camera Ribbon Cable**:
   - Gently flip up the tiny black locking tab on the ESP32-CAM's CSI connector.
   - Slide the OV2640 ribbon cable in firmly with the **metallic contacts facing down toward the PCB** (blue stiffener facing up).
   - Press the black locking tab back down to lock it.
   - *(Optional)* Put a tiny piece of electrical tape on the back of the metal camera housing so it doesn't short against the SD card slot.

2. **Connect for Flashing & Power**:
   - **Option A — Using an ESP32-CAM-MB USB Shield (Recommended)**:
     1. Snap the ESP32-CAM onto the USB shield (make sure pins align properly and the antenna end is not reversed).
     2. Plug a data-capable Micro-USB cable into your PC.
   - **Option B — Using an FTDI USB-to-TTL Adapter**:
     1. Set the FTDI voltage jumper to **5V** (3.3V often causes brownout resets when Wi-Fi/camera turns on).
     2. Wire the pins:
        - FTDI `VCC (5V)` -> ESP32-CAM `5V`
        - FTDI `GND` -> ESP32-CAM `GND`
        - FTDI `TX` -> ESP32-CAM `U0R` (`GPIO 3`)
        - FTDI `RX` -> ESP32-CAM `U0T` (`GPIO 1`)
     3. **Enable Flashing Mode**: Connect a jumper wire between ESP32-CAM **`GPIO 0` and `GND`** before plugging into USB.
     4. After uploading finishes, **remove the `GPIO 0` to `GND` jumper** and press the **RST** button on the bottom of the ESP32-CAM so it boots normally.

> [!WARNING]
> **Avoid Brownout Resets**: If the Serial Monitor prints `Brownout detector was triggered`, your USB port or jumper wire is dropping voltage. Use a shorter, thicker USB cable, a powered USB hub, or a dedicated 5V 2A phone charger after flashing.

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

2. **Edit [sensor-node.ino](file:///c:/Users/snake/OneDrive/Desktop/FYP/apps/firmware/sensor-node/sensor-node.ino) (lines 20–30)**:
   ```cpp
   const char* WIFI_SSID     = "YOUR_2.4GHZ_WIFI_SSID";
   const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
   const char* GATEWAY_HOST  = "YOUR_LAPTOP_IPV4"; // e.g. "192.168.1.100"
   const int   GATEWAY_PORT  = 8000;
   ```

3. **Edit [cam-node.ino](file:///c:/Users/snake/OneDrive/Desktop/FYP/apps/firmware/cam-node/cam-node.ino) (lines 16–24)**:
   ```cpp
   const char* WIFI_SSID     = "YOUR_2.4GHZ_WIFI_SSID";
   const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
   const char* GATEWAY_HOST  = "YOUR_LAPTOP_IPV4"; // e.g. "192.168.1.100"
   const int   GATEWAY_PORT  = 8000;
   ```

4. **Allow Port 8000 in Windows Firewall**:
   - When you first start `uvicorn --host 0.0.0.0 --port 8000`, Windows Defender Firewall may pop up—click **Allow access** (check both Private and Public if using a hotspot).
   - Or run this in an **Administrator PowerShell** so ESP32 boards aren't blocked:
     ```powershell
     New-NetFirewallRule -DisplayName "FYP Edge Gateway 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
     ```

---

## Step 7: Flash Both Boards

1. **Flash Sensor Node (`sensor-node.ino`)**:
   - Connect ESP32 Dev Board via USB.
   - Select **Board**: `ESP32 Dev Module`.
   - Select the correct **COM Port**.
   - Click **Upload** (if it sticks on `Connecting........`, hold the **`BOOT`** button on the ESP32 until uploading starts).
   - Open **Serial Monitor** at **`115200` baud** to verify Wi-Fi connection.

2. **Flash Vision Node (`cam-node.ino`)**:
   - Connect ESP32-CAM (with `GPIO 0 -> GND` if using FTDI, or via ESP32-CAM-MB shield).
   - Select **Board**: `AI Thinker ESP32-CAM`.
   - Set **Partition Scheme**: `Huge APP (3MB No OTA/1MB SPIFFS)` (if available).
   - Select the **COM Port** and click **Upload**.
   - *(FTDI users)* Disconnect `GPIO 0` from `GND` and press **RST**.
   - Open **Serial Monitor** at **`115200` baud** and verify `[Camera] Initialized successfully.` and Wi-Fi connection.

---

## Step 8: Start the Edge Gateway & Live Dashboard

1. Open a terminal in `C:\Users\snake\OneDrive\Desktop\FYP` and start the FastAPI Edge Gateway:
   ```powershell
   py -3.13 -m uvicorn apps.edge-gateway.ingest.server:app --host 0.0.0.0 --port 8000
   ```
2. Open your browser to:
   - **`http://localhost:8000/`** (or **`http://localhost:8000/dashboard`**)
3. Watch the Serial Monitors on both ESP32 boards:
   - Sensor node should print `[HTTP] POST 200 OK` every 5 seconds.
   - ESP32-CAM should print `[HTTP] POST frame 200 OK` every 10 seconds.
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
