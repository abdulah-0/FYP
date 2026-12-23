"""
Generates the Final Year Project Defense PowerPoint Presentation (.pptx)
for Forest Fire Guardian with a clean light theme, popping black typography,
concise slides, exact old-solution models, and light-themed benchmark charts.
Output: docs/Forest_Fire_Guardian_FYP_Defense.pptx
"""

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT_DIR / "docs" / "ppt_assets"
OUT_PPT = ROOT_DIR / "docs" / "Forest_Fire_Guardian_FYP_Defense.pptx"

# Clean Light Theme Palette with Popping Black Text
BG_LIGHT = RGBColor(248, 250, 252)      # #F8FAFC
CARD_WHITE = RGBColor(255, 255, 255)    # #FFFFFF
ALT_ROW = RGBColor(241, 245, 249)       # #F1F5F9
HEADER_DARK = RGBColor(15, 23, 42)      # #0F172A
TEXT_BLACK = RGBColor(15, 23, 42)       # #0F172A (Crisp popping black)
TEXT_MUTED = RGBColor(71, 85, 105)      # #475569
BORDER_LIGHT = RGBColor(203, 213, 225)  # #CBD5E1

ACCENT_ORANGE = RGBColor(234, 88, 12)   # #EA580C
ACCENT_GREEN = RGBColor(5, 150, 105)    # #059669
ACCENT_BLUE = RGBColor(2, 132, 199)     # #0284C7
ACCENT_AMBER = RGBColor(217, 119, 6)    # #D97706
ACCENT_PURPLE = RGBColor(124, 58, 237)  # #7C3AED


def generate_charts() -> tuple[Path, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("default")

    # 1. Comparative Benchmark Chart (Light Theme)
    fig, ax = plt.subplots(figsize=(6.6, 4.0), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    metrics = ["Accuracy", "Precision", "Recall", "Specificity"]
    mm_vals = [98.0, 94.59, 100.0, 96.92]
    vis_vals = [75.0, 66.67, 57.14, 84.62]
    sen_vals = [35.0, 35.0, 100.0, 0.0]

    x = np.arange(len(metrics))
    w = 0.25
    b1 = ax.bar(x - w, mm_vals, width=w, label="Proposed Multi-Modal", color="#059669")
    b2 = ax.bar(x, vis_vals, width=w, label="Vision Alone", color="#0284C7")
    b3 = ax.bar(x + w, sen_vals, width=w, label="Sensor Alone", color="#EA580C")

    ax.set_ylim(0, 116)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_ylabel("Score (%)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_title("100-Scenario Benchmark Comparison", fontsize=12, fontweight="bold", color="#0F172A", pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")
    ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9)

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.0f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color="#0F172A",
            )

    plt.tight_layout()
    chart_comp = ASSETS_DIR / "benchmark_comparison.png"
    plt.savefig(chart_comp, dpi=200)
    plt.close(fig)

    # 2. False Alarm Rate (FAR) Chart (Light Theme)
    fig, ax = plt.subplots(figsize=(5.4, 3.6), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    systems = ["Proposed\nMulti-Modal", "Vision\nAlone", "Sensor\nAlone"]
    fars = [3.08, 15.38, 100.0]
    colors = ["#059669", "#D97706", "#DC2626"]
    bars = ax.bar(systems, fars, color=colors, width=0.48)
    ax.set_ylim(0, 116)
    ax.set_ylabel("False Alarm Rate (%)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_title("False Alarm Rate (Lower is Better)", fontsize=12, fontweight="bold", color="#0F172A", pad=10)
    ax.tick_params(axis="x", labelsize=10, colors="#0F172A")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#94A3B8")

    for bar in bars:
        h = bar.get_height()
        ax.annotate(
            f"{h:.2f}%",
            xy=(bar.get_x() + bar.get_width() / 2, h),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color="#0F172A",
        )

    plt.tight_layout()
    chart_far = ASSETS_DIR / "far_comparison.png"
    plt.savefig(chart_far, dpi=200)
    plt.close(fig)

    return chart_comp, chart_far


def set_slide_bg(slide, color=BG_LIGHT):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str = "", page_num: int = 0):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.09))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_ORANGE
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(12.1), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = TEXT_BLACK

    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(14)
        p2.font.bold = True
        p2.font.color.rgb = ACCENT_BLUE

    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(12.1), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fp.text = f"Forest Fire Guardian  |  CUI Islamabad FYP Defense          Slide {page_num}"
    fp.font.size = Pt(10)
    fp.font.color.rgb = TEXT_MUTED


def add_card(slide, left, top, width, height, title: str, bullets: list[str], accent=ACCENT_BLUE):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_WHITE
    card.line.color.rgb = BORDER_LIGHT
    card.line.width = Pt(1.2)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.07))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.18), Inches(width - 0.44), Inches(height - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.size = Pt(16)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(13.5)
        p.font.color.rgb = TEXT_BLACK
        p.space_after = Pt(6)


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], col_widths=None):
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table

    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = Inches(w)

    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = HEADER_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(12.5)
        p.font.bold = True
        p.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, row in enumerate(rows):
        is_proposed = "Proposed" in row[0]
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            if is_proposed:
                cell.fill.fore_color.rgb = RGBColor(236, 253, 245)  # Soft emerald tint
            else:
                cell.fill.fore_color.rgb = CARD_WHITE if r_idx % 2 == 0 else ALT_ROW
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(12)
            p.font.color.rgb = ACCENT_GREEN if is_proposed else TEXT_BLACK
            if is_proposed:
                p.font.bold = True


def build_presentation():
    chart_comp, chart_far = generate_charts()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------------- SLIDE 1: TITLE ----------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1)

    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = ACCENT_ORANGE
    top_bar.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.9), Inches(4.8), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = RGBColor(255, 237, 213)
    badge.line.color.rgb = ACCENT_ORANGE
    bp = badge.text_frame.paragraphs[0]
    bp.text = "FINAL YEAR PROJECT DEFENSE  |  CUI ISLAMABAD"
    bp.alignment = PP_ALIGN.CENTER
    bp.font.size = Pt(11.5)
    bp.font.bold = True
    bp.font.color.rgb = ACCENT_ORANGE

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.65), Inches(11.7), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "AI-Based Forest Fire Detection System\nwith Satellite-Assisted Deforestation Risk Mapping"
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = TEXT_BLACK

    p_sub = tf.add_paragraph()
    p_sub.text = "\nForest Fire Guardian — Multi-Modal Edge AI, Sentinel-2 NDVI & Real-Time GIS"
    p_sub.font.size = Pt(17)
    p_sub.font.bold = True
    p_sub.font.color.rgb = ACCENT_BLUE

    add_card(
        s1, 0.8, 4.45, 6.2, 2.35,
        "Group Members",
        [
            "Abdullah Khalid        —  FA23-BCE-052",
            "Abdul Ahad Khan        —  FA23-BCE-008",
            "Abdul Rehman Khan   —  FA23-BCE-009",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s1, 7.3, 4.45, 5.2, 2.35,
        "Supervision & Department",
        [
            "Supervisor: Sir Bilawal Behram",
            "Department of Computer Engineering",
            "COMSATS University Islamabad",
        ],
        accent=ACCENT_ORANGE,
    )

    # ---------------- SLIDE 2: INTRODUCTION ----------------
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, "1. Introduction & Problem Statement", "Early wildfire detection for peri-urban reserves like Margalla Hills", 2)

    add_card(
        s2, 0.6, 1.4, 5.9, 2.75,
        "Why It Matters",
        [
            "Seasonal brush & pine fires destroy biodiversity and degrade urban air quality.",
            "Manual patrolling is slow, costly, and blind at night.",
            "Minutes of delay turn small ignitions into major fires.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s2, 6.8, 1.4, 5.9, 2.75,
        "Core Objective",
        [
            "Build a low-cost, real-time multi-modal fire warning system.",
            "Fuse IoT sensors, Edge CV, weather risk, and satellite NDVI.",
            "Achieve >= 95% accuracy with minimal false alarms.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s2, 0.6, 4.45, 12.1, 2.25,
        "UN Sustainable Development Goals (SDGs)",
        [
            "SDG 9 (Innovation): Low-cost Edge-AI architecture on ESP32 + Raspberry Pi 4B.",
            "SDG 11 & 13 (Communities & Climate): Protects Islamabad & cuts wildfire CO2.",
            "SDG 15 (Life on Land): Maps deforestation fuel risk via Sentinel-2 NDVI.",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 3: OLD SOLUTIONS (WITH MODELS & TECH) ----------------
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, "2. Existing (Old) Solutions & Models Used", "What prior systems used and why single-modality approaches fall short", 3)

    add_table(
        s3, 0.6, 1.35, 12.1, 4.3,
        ["Old Approach", "Models & Tech Used", "Strengths", "Key Limitations"],
        [
            ["WSN Threshold / Basic ML", "DHT11/MQ-2 + Arduino/ESP8266; Fixed Thresholds, SVM, Logistic Regression", "Low cost, senses under canopy", "100% FAR in heatwave/fog tests; no visual proof"],
            ["Camera-Only Vision", "CCTV / IP Cameras + YOLOv5/v8, Faster R-CNN, ResNet-50, MobileNetV2", "Wide view & visual flame check", "Fails at night (15 FN) & false triggers on sun glare"],
            ["Satellite Remote Sensing", "MODIS (1 km), VIIRS (375 m) Thermal + Sentinel-2 NDVI/NBR via GEE", "Broad landscape & fuel mapping", "Multi-day revisit latency; blocked by cloud cover"],
            ["Manual Watchtowers", "Human rangers with optical lookouts & radios", "Direct human judgment", "High labor cost, slow response, poor night range"],
            ["Proposed: Forest Fire Guardian", "Random Forest (ONNX) + SigLIP2 INT8 (ONNX) + Canadian FWI + Sentinel-2 NDVI", "98.0% Acc, 100% Recall, 3.08% FAR", "Requires 2.4 GHz Wi-Fi link to local Pi gateway"],
        ],
        col_widths=[2.5, 4.0, 2.5, 3.1],
    )

    add_card(
        s3, 0.6, 5.85, 12.1, 1.0,
        "Research Gap",
        [
            "Prior systems rely on a single modality. Fusing all four modalities with nighttime/rain adaptation eliminates both glare false positives and night misses.",
        ],
        accent=ACCENT_AMBER,
    )

    # ---------------- SLIDE 4: OUR SOLUTION ----------------
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, "3. Our Solution: Four-Pillar Fusion", "Combining ground hardware, Edge AI, weather, and satellite intelligence", 4)

    add_card(
        s4, 0.6, 1.4, 5.9, 2.5,
        "1. IoT Ground Sensors (40% Weight)",
        [
            "DHT11/22 (Temp/RH), MQ-2 (Gas/Smoke), IR Flame.",
            "Rate-of-change features (dT/dt, dRH/dt).",
            "Random Forest ONNX (403.7 KB).",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s4, 6.8, 1.4, 5.9, 2.5,
        "2. Edge Computer Vision (30% Weight)",
        [
            "USB Webcam / camera frames -> Fire, Smoke, Normal.",
            "Pretrained SigLIP2 quantized to INT8 ONNX (82.5 MB).",
            "Runs on 1 GB Raspberry Pi 4B without PyTorch.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s4, 0.6, 4.2, 5.9, 2.5,
        "3. Weather Spread Risk (20% Weight)",
        [
            "Live OpenWeatherMap API (15-min cache).",
            "Canadian FWI thermal dryness & wind model.",
            "Rain >= 5 mm suppresses fog/mist false alarms.",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s4, 6.8, 4.2, 5.9, 2.5,
        "4. Satellite NDVI Layer (10% Weight)",
        [
            "Sentinel-2 NDVI = (B8 - B4) / (B8 + B4).",
            "390-cell Margalla Hills fuel vulnerability grid.",
            "Fast Haversine lookup (0.161 ms).",
        ],
        accent=ACCENT_PURPLE,
    )

    # ---------------- SLIDE 5: SYSTEM ARCHITECTURE ----------------
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, "4. End-to-End System Architecture", "Dual-node field sensing -> Raspberry Pi 4B Gateways -> Vercel GIS Dashboard", 5)

    stages = [
        ("1. Field Nodes (x2)", "ESP32 Sensors + USB Cam\nTemp, RH, Gas, Flame, JPEG\nWi-Fi HTTP POST", ACCENT_ORANGE),
        ("2. Pi 4B Gateways (x2)", "FastAPI + ONNX Runtime\nRF + SigLIP2 + FWI + NDVI\nSQLite + Telegram", ACCENT_GREEN),
        ("3. Cloudflare Tunnel", "HTTPS + WSS Bridge\nZero Port Forwarding\nSecure Remote Access", ACCENT_BLUE),
        ("4. Vercel Dashboard", "Leaflet GIS + Chart.js\nDual Camera Feeds\nWebSocket Live Push", ACCENT_PURPLE),
    ]
    for idx, (st_title, st_body, st_col) in enumerate(stages):
        x_pos = 0.6 + idx * 3.1
        box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_pos), Inches(1.5), Inches(2.8), Inches(2.3))
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_WHITE
        box.line.color.rgb = st_col
        box.line.width = Pt(2.2)
        tf = box.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = st_title
        p1.font.size = Pt(14.5)
        p1.font.bold = True
        p1.font.color.rgb = st_col
        p1.alignment = PP_ALIGN.CENTER
        p2 = tf.add_paragraph()
        p2.text = f"\n{st_body}"
        p2.font.size = Pt(12)
        p2.font.color.rgb = TEXT_BLACK
        p2.alignment = PP_ALIGN.CENTER

        if idx < 3:
            arr = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x_pos + 2.83), Inches(2.5), Inches(0.24), Inches(0.28))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEXT_BLACK
            arr.line.fill.background()

    add_card(
        s5, 0.6, 4.2, 12.1, 2.5,
        "Key Engineering Highlights",
        [
            "1 GB Raspberry Pi Ready: INT8 ONNX Runtime cut dependencies from ~2.5 GB (PyTorch) to ~90 MB.",
            "Dual-Node / Dual-Pi Support: One Vercel dashboard monitors Node 1 & Node 2 simultaneously.",
            "Resilient Edge Processing: Detection, fusion, SQLite logging, and Telegram alerts run locally on the Pi.",
        ],
        accent=ACCENT_BLUE,
    )

    # ---------------- SLIDE 6: HARDWARE & WIRING ----------------
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, "5. Hardware Setup & Pin Mapping", "Low-cost ESP32 node + USB Webcam + Raspberry Pi 4B", 6)

    add_table(
        s6, 0.6, 1.4, 7.6, 3.6,
        ["Component", "Pin", "ESP32 Pin", "Power", "Role"],
        [
            ["DHT11 / DHT22", "DATA", "GPIO 14", "3.3V", "Temperature & Relative Humidity"],
            ["IR Flame Sensor", "DOUT", "GPIO 15", "3.3V", "Active LOW optical flame trigger"],
            ["MQ-2 Gas/Smoke", "AOUT", "GPIO 13", "5.0V", "ADC2 sampled during 30 ms Wi-Fi pause"],
            ["USB Webcam", "USB", "Pi 4B / PC", "5.0V", "640x480 live JPEG stream (fswebcam/cv2)"],
        ],
        col_widths=[1.6, 0.8, 1.2, 0.8, 3.2],
    )

    add_card(
        s6, 8.5, 1.4, 4.2, 3.6,
        "ADC2 + Wi-Fi Design",
        [
            "ESP32 blocks ADC2 analogRead() when Wi-Fi is active.",
            "Firmware briefly turns Wi-Fi off (30 ms), averages 5 MQ-2 samples, then reconnects and POSTs JSON.",
        ],
        accent=ACCENT_ORANGE,
    )

    add_card(
        s6, 0.6, 5.3, 12.1, 1.4,
        "Prototype Cost Summary",
        [
            "ESP32 Board + Sensors (DHT, MQ-2, IR Flame) + USB Webcam + Breadboard + Raspberry Pi 4B = ~PKR 23,000 per node (within PKR 25,000 target).",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 7: ADAPTIVE FUSION & AI ----------------
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, "6. Edge AI & Adaptive Multi-Modal Fusion", "Context-aware weighting across day, night, rain, and active flame", 7)

    add_card(
        s7, 0.6, 1.4, 12.1, 1.45,
        "Weighted Fusion Formula",
        [
            "Confidence  =  (W_S x S_sensor) + (W_V x S_vision) + (W_W x S_weather) + (W_D x S_deforest)     ->     Safe | Warning | High Risk | Fire Detected",
        ],
        accent=ACCENT_AMBER,
    )

    add_card(
        s7, 0.6, 3.15, 3.8, 3.5,
        "Daylight Mode (05:00-20:00)",
        [
            "Weights: 40% Sensor, 30% Vision, 20% Weather, 10% NDVI.",
            "Rejects solar glare on camera using normal ground readings.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s7, 4.75, 3.15, 3.8, 3.5,
        "Nighttime Mode (20:00-05:00)",
        [
            "Weights: 60% Sensor, 10% Vision, 20% Weather, 10% NDVI.",
            "Detects dark smoldering fires via gas + dT/dt alone.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s7, 8.9, 3.15, 3.8, 3.5,
        "Rain & Flame Overrides",
        [
            "Rain >= 5 mm: Suppresses fog/mist optical false alarms.",
            "IR Flame OR Vision >= 90%: Forces Fire Detected (>= 92%).",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 8: DASHBOARD & ALERTS ----------------
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, "7. GIS Dashboard, SQLite & Emergency Alerts", "Live monitoring on Vercel connected to dual Raspberry Pi gateways", 8)

    add_card(
        s8, 0.6, 1.4, 5.9, 2.5,
        "Leaflet GIS & NDVI Map",
        [
            "Margalla Hills map with Sentinel-2 NDVI grid overlay.",
            "Live markers & threat circles (250 m Safe -> 700 m Fire).",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s8, 6.8, 1.4, 5.9, 2.5,
        "WebSockets & Dual Feeds",
        [
            "Live push via /ws/telemetry (with 2s HTTP fallback).",
            "Side-by-side Node 1 & Node 2 camera feeds + Chart.js.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s8, 0.6, 4.2, 5.9, 2.5,
        "SQLite History (telemetry.db)",
        [
            "Indexed storage of all sensor readings & timestamps.",
            "Powers live charts & incident history queries.",
        ],
        accent=ACCENT_PURPLE,
    )
    add_card(
        s8, 6.8, 4.2, 5.9, 2.5,
        "Instant Emergency Dispatch",
        [
            "60s cooldown prevents alert spam.",
            "Sends Telegram Bot notifications & webhooks on Fire.",
        ],
        accent=ACCENT_ORANGE,
    )

    # ---------------- SLIDE 9: RESULTS & BENCHMARKS ----------------
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, "8. Experimental Results & Benchmarking", "100 edge-case scenarios + 23 automated unit/integration tests passing", 9)

    s9.shapes.add_picture(str(chart_comp), Inches(0.55), Inches(1.3), width=Inches(6.45))
    s9.shapes.add_picture(str(chart_far), Inches(7.25), Inches(1.3), width=Inches(5.5))

    add_table(
        s9, 0.55, 5.15, 12.2, 1.75,
        ["Metric", "Proposed Multi-Modal", "Single-Modality Baselines", "Target Met?"],
        [
            ["Accuracy & F1-Score", "98.0% Accuracy  |  0.9722 F1  (TP=35, TN=63, FP=2, FN=0)", "Sensor: 35.0%  |  Vision: 75.0%", "Yes (>= 95%)"],
            ["Recall & False Alarm Rate", "100.0% Recall (0 missed fires)  |  3.08% FAR", "Sensor FAR: 100%  |  Vision FN: 15", "Yes (<= 5% FAR)"],
            ["Gateway Cycle Latency", "51.54 ms mean (47.54 ms median)  |  RF: 89.80% Acc", "NDVI: 0.16 ms  |  Fusion: 0.02 ms", "Yes (<= 100 ms)"],
        ],
        col_widths=[2.5, 4.7, 3.3, 1.7],
    )

    # ---------------- SLIDE 10: CONCLUSION & FUTURE WORK ----------------
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, "9. Conclusion & Future Work", "Validated real-time edge system ready for forest reserve scaling", 10)

    add_card(
        s10, 0.6, 1.4, 5.9, 2.6,
        "Conclusion",
        [
            "Built end-to-end system (ESP32 + Webcam -> Pi 4B -> Vercel).",
            "Achieved 98.0% accuracy, 100% recall, and 3.08% FAR.",
            "Quantized to ONNX to run smoothly on 1 GB Pi 4B.",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s10, 6.8, 1.4, 5.9, 2.6,
        "Current Limitations",
        [
            "2.4 GHz Wi-Fi limits long-range outdoor deployment.",
            "30 ms Wi-Fi pause needed per cycle for ADC2 MQ-2 read.",
            "NDVI cache requires GEE sync for live satellite updates.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s10, 0.6, 4.3, 12.1, 2.4,
        "Future Extensions",
        [
            "LoRaWAN Mesh (SX1278) for multi-kilometer forest ridge coverage.",
            "Solar + LiFePO4 + IP65 weatherproof field enclosures.",
            "Thermal IR array (MLX90640) & automated drone dispatch for CDA / Forestry teams.",
            "Thank You!  —  Questions & Live Hardware Demo",
        ],
        accent=ACCENT_BLUE,
    )

    prs.save(str(OUT_PPT))
    print(f"Presentation saved successfully to: {OUT_PPT}")


if __name__ == "__main__":
    build_presentation()
