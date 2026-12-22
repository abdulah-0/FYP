"""
Generates the Final Year Project Defense PowerPoint Presentation (.pptx)
for Forest Fire Guardian, complete with embedded matplotlib benchmark charts.
Output: docs/Forest_Fire_Guardian_FYP_Defense.pptx
"""

import os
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

# Color Palette (Modern Dark Slate + Amber/Emerald Engineering Theme)
BG_DARK = RGBColor(15, 23, 42)        # #0F172A
CARD_BG = RGBColor(30, 41, 59)        # #1E293B
ACCENT_ORANGE = RGBColor(249, 115, 22) # #F97316
ACCENT_GREEN = RGBColor(16, 185, 129)  # #10B981
ACCENT_BLUE = RGBColor(56, 189, 248)   # #38BDF8
ACCENT_AMBER = RGBColor(245, 158, 11)  # #F59E0B
TEXT_WHITE = RGBColor(248, 250, 252)   # #F8FAFC
TEXT_MUTED = RGBColor(148, 163, 184)   # #94A3B8
BORDER_GRAY = RGBColor(51, 65, 85)     # #334155


def generate_charts() -> tuple[Path, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("dark_background")

    # 1. Comparative Benchmark Chart (Multi-Modal vs Single Modalities)
    fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=200)
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#1E293B")

    metrics = ["Accuracy (%)", "Precision (%)", "Recall (%)", "Specificity (%)"]
    mm_vals = [98.0, 94.59, 100.0, 96.92]
    vis_vals = [75.0, 66.67, 57.14, 84.62]
    sen_vals = [35.0, 35.0, 100.0, 0.0]

    x = np.arange(len(metrics))
    w = 0.25
    b1 = ax.bar(x - w, mm_vals, width=w, label="Proposed Multi-Modal", color="#10B981")
    b2 = ax.bar(x, vis_vals, width=w, label="Vision Alone", color="#38BDF8")
    b3 = ax.bar(x + w, sen_vals, width=w, label="Sensor Alone", color="#F97316")

    ax.set_ylim(0, 115)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=10, color="#F8FAFC")
    ax.set_ylabel("Percentage (%)", fontsize=10, color="#F8FAFC")
    ax.set_title("100-Scenario Edge-Case Benchmark Comparison", fontsize=12, fontweight="bold", color="#F8FAFC", pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.25, color="#94A3B8")
    ax.legend(loc="upper right", frameon=True, facecolor="#0F172A", edgecolor="#334155", fontsize=9)

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.0f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.5, color="#E2E8F0")

    plt.tight_layout()
    chart_comp = ASSETS_DIR / "benchmark_comparison.png"
    plt.savefig(chart_comp, dpi=200)
    plt.close(fig)

    # 2. False Alarm Rate (FAR) Chart
    fig, ax = plt.subplots(figsize=(5.5, 3.6), dpi=200)
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#1E293B")

    systems = ["Proposed\nMulti-Modal", "Vision\nAlone", "Sensor\nAlone"]
    fars = [3.08, 15.38, 100.0]
    colors = ["#10B981", "#F59E0B", "#EF4444"]
    bars = ax.bar(systems, fars, color=colors, width=0.5)
    ax.set_ylim(0, 115)
    ax.set_ylabel("False Alarm Rate (%)", fontsize=10, color="#F8FAFC")
    ax.set_title("False Alarm Rate (Lower is Better)", fontsize=12, fontweight="bold", color="#F8FAFC", pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.25, color="#94A3B8")

    for bar in bars:
        h = bar.get_height()
        ax.annotate(f"{h:.2f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 4), textcoords="offset points", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#F8FAFC")

    plt.tight_layout()
    chart_far = ASSETS_DIR / "far_comparison.png"
    plt.savefig(chart_far, dpi=200)
    plt.close(fig)

    return chart_comp, chart_far


def set_slide_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str = "", page_num: int = 0):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT_ORANGE
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(11.5), Inches(0.6))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(13)
        p2.font.color.rgb = ACCENT_BLUE

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.1), Inches(12.1), Inches(0.3))
    fp = ft.text_frame.paragraphs[0]
    fp.text = f"Forest Fire Guardian | CUI Islamabad Final Year Project Defense          Slide {page_num}"
    fp.font.size = Pt(10)
    fp.font.color.rgb = TEXT_MUTED


def add_card(slide, left, top, width, height, title: str, bullets: list[str], accent=ACCENT_BLUE):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = CARD_BG
    card.line.color.rgb = BORDER_GRAY
    card.line.width = Pt(1)

    # Left/Top accent strip
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.size = Pt(15)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(12.5)
        p.font.color.rgb = TEXT_WHITE
        p.space_after = Pt(4)


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], col_widths=None):
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table

    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = Inches(w)

    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(15, 23, 42)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = ACCENT_AMBER

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = CARD_BG if r_idx % 2 == 0 else RGBColor(24, 34, 52)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(11.5)
            p.font.color.rgb = TEXT_WHITE
            if r_idx == len(rows) - 1 and "Proposed" in row[0]:
                p.font.bold = True
                p.font.color.rgb = ACCENT_GREEN


def build_presentation():
    chart_comp, chart_far = generate_charts()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------------- SLIDE 1: TITLE ----------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1)

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.1), Inches(4.5), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = CARD_BG
    badge.line.color.rgb = ACCENT_ORANGE
    bp = badge.text_frame.paragraphs[0]
    bp.text = "FINAL YEAR PROJECT DEFENSE  |  CUI ISLAMABAD"
    bp.alignment = PP_ALIGN.CENTER
    bp.font.size = Pt(11)
    bp.font.bold = True
    bp.font.color.rgb = ACCENT_ORANGE

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.85), Inches(11.7), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "AI-Based Forest Fire Detection System\nwith Satellite-Assisted Deforestation Risk Mapping"
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = TEXT_WHITE

    p_sub = tf.add_paragraph()
    p_sub.text = "\nForest Fire Guardian: Multi-Modal Edge AI, ESP32-CAM Sensing, Sentinel-2 NDVI & Real-Time GIS"
    p_sub.font.size = Pt(16)
    p_sub.font.color.rgb = ACCENT_BLUE

    add_card(
        s1, 0.8, 4.7, 5.7, 2.0,
        "Project Team (Update Names)",
        [
            "Student-1 Name (CIIT/FA23-BCE-001/ISB)",
            "Student-2 Name (CIIT/FA23-BCE-002/ISB)",
            "Student-3 Name (CIIT/FA23-BCE-003/ISB)",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s1, 6.8, 4.7, 5.7, 2.0,
        "Department & Supervision",
        [
            "Department of Computer Engineering",
            "COMSATS University Islamabad",
            "Supervisor: Dr. Supervisor Name",
            "December 2026",
        ],
        accent=ACCENT_ORANGE,
    )

    # ---------------- SLIDE 2: INTRODUCTION & MOTIVATION ----------------
    s2 = prs.slides.add_slide(blank)
    set_slide_bg(s2)
    add_header(s2, "1. Introduction & Motivation", "Protecting forest reserves like Margalla Hills National Park through early edge intelligence", 2)

    add_card(
        s2, 0.6, 1.35, 5.9, 2.7,
        "Real-World Problem",
        [
            "Dry-season brush & pine fires in Margalla Hills (Islamabad) cause severe ecological and air-quality damage.",
            "Manual patrolling has high labor cost and delayed discovery.",
            "Late detection turns small smoldering ignitions into uncontrollable crown fires.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s2, 6.8, 1.35, 5.9, 2.7,
        "Problem Statement",
        [
            "There is a need for a low-cost, low-latency, multi-modal detection system.",
            "Must fuse ground IoT telemetry, optical vision, weather risk, and satellite fuel vulnerability.",
            "Must maintain 100% fire recall while suppressing false alarms across day, night, glare, and rain.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s2, 0.6, 4.3, 12.1, 2.4,
        "Alignment with UN Sustainable Development Goals (SDGs)",
        [
            "SDG 9 (Industry, Innovation & Infrastructure): Low-cost embedded Edge-AI architecture (ESP32-CAM + Raspberry Pi 4B).",
            "SDG 11 (Sustainable Cities & Communities) & SDG 3: Protects peri-urban Islamabad communities from wildfire & smoke.",
            "SDG 13 (Climate Action) & SDG 15 (Life on Land): Prevents massive CO2 release and monitors deforestation via Sentinel-2 NDVI.",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 3: OLD SOLUTIONS & LIMITATIONS ----------------
    s3 = prs.slides.add_slide(blank)
    set_slide_bg(s3)
    add_header(s3, "2. Existing (Old) Solutions & Limitations", "Why single-modality wildfire systems fail in real-world environments", 3)

    add_table(
        s3, 0.6, 1.3, 12.1, 4.0,
        ["Existing Solution", "How It Works", "Strengths", "Critical Limitations"],
        [
            ["Manual Watchtowers & Patrols", "Human visual spotting from towers", "Direct human verification", "Slow response, high cost, ineffective at night/haze"],
            ["WSN Threshold Nodes", "Gas/Temp/Humidity threshold rules on MCU", "Low cost, works under canopy", "100% FAR in heatwave/fog tests; no visual proof"],
            ["Camera-Only Deep Learning", "RGB camera running CNN / ViT smoke detection", "Wide field of view, visual confirmation", "Fails at night (15 FN) & triggers on sun glare (15.38% FAR)"],
            ["Satellite Thermal / NDVI", "Sentinel-2 / MODIS orbital passes", "Large-scale fuel & deforestation view", "Multi-day revisit latency; blocked by cloud cover"],
            ["Proposed: Forest Fire Guardian", "4-Modality Adaptive Fusion + Edge AI", "98.0% Acc, 100% Recall, 3.08% FAR", "Requires local 2.4 GHz Wi-Fi link to Pi gateway"],
        ],
        col_widths=[2.6, 3.0, 2.8, 3.7],
    )

    add_card(
        s3, 0.6, 5.55, 12.1, 1.25,
        "Core Research Gap",
        [
            "Existing work treats ground sensors, vision, weather, and satellite data in isolation. Combining all four with context-aware weighting eliminates both false positives (glare/mist) and false negatives (nighttime fires).",
        ],
        accent=ACCENT_AMBER,
    )

    # ---------------- SLIDE 4: OUR SOLUTION ----------------
    s4 = prs.slides.add_slide(blank)
    set_slide_bg(s4)
    add_header(s4, "3. Our Solution: Forest Fire Guardian", "Four-pillar multi-modal architecture engineered for low-cost edge deployment", 4)

    add_card(
        s4, 0.6, 1.35, 5.9, 2.55,
        "Pillar 1: IoT Ground Sensors (40% Base)",
        [
            "DHT22 (Temp/RH), MQ-2 (Gas/Smoke), IR Flame (760-1100 nm).",
            "Temporal rate-of-change deltas (dT/dt, dRH/dt).",
            "Random Forest classifier exported to 403.7 KB ONNX.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s4, 6.8, 1.35, 5.9, 2.55,
        "Pillar 2: Edge Computer Vision (30% Base)",
        [
            "OV2640 camera frames classified as Fire / Smoke / Normal.",
            "Pretrained SigLIP2 quantized to 82.5 MB INT8 ONNX.",
            "Runs locally on 1 GB Raspberry Pi 4B without PyTorch.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s4, 0.6, 4.15, 5.9, 2.55,
        "Pillar 3: Meteorological Weather (20% Base)",
        [
            "OpenWeatherMap live API with 15-min TTL cache.",
            "Canadian Fire Weather Index (FWI) dryness & wind spread.",
            "Automatically triggers rain-smoke suppression (>= 5 mm).",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s4, 6.8, 4.15, 5.9, 2.55,
        "Pillar 4: Satellite Deforestation (10% Base)",
        [
            "Sentinel-2 NDVI = (B8 - B4) / (B8 + B4) fuel mapping.",
            "390-cell spatial cache for Margalla Hills National Park.",
            "Sub-millisecond Haversine lookup (0.161 ms).",
        ],
        accent=ACCENT_AMBER,
    )

    # ---------------- SLIDE 5: SYSTEM ARCHITECTURE ----------------
    s5 = prs.slides.add_slide(blank)
    set_slide_bg(s5)
    add_header(s5, "4. End-to-End System Architecture", "Dual-node field sensing -> Edge AI Gateways -> Cloud Tunnel -> Vercel GIS Dashboard", 5)

    stages = [
        ("1. Field Nodes (x2)", "ESP32-CAM + Sensors\nDHT22, MQ-2, IR Flame\nWi-Fi HTTP POST (10s)", ACCENT_ORANGE),
        ("2. Pi 4B Gateways (x2)", "FastAPI + ONNX Runtime\nRF + SigLIP2 + FWI + NDVI\nSQLite DB + Telegram", ACCENT_GREEN),
        ("3. Secure Tunnel", "Cloudflare Tunnel\nHTTPS + WSS Bridge\nZero Port Forwarding", ACCENT_BLUE),
        ("4. Vercel Dashboard", "Leaflet GIS + Chart.js\nDual Camera Feeds\nWebSocket Live Push", ACCENT_AMBER),
    ]
    for idx, (st_title, st_body, st_col) in enumerate(stages):
        x_pos = 0.6 + idx * 3.1
        box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x_pos), Inches(1.5), Inches(2.8), Inches(2.2))
        box.fill.solid()
        box.fill.fore_color.rgb = CARD_BG
        box.line.color.rgb = st_col
        box.line.width = Pt(2)
        tf = box.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = st_title
        p1.font.size = Pt(14)
        p1.font.bold = True
        p1.font.color.rgb = st_col
        p1.alignment = PP_ALIGN.CENTER
        p2 = tf.add_paragraph()
        p2.text = f"\n{st_body}"
        p2.font.size = Pt(11.5)
        p2.font.color.rgb = TEXT_WHITE
        p2.alignment = PP_ALIGN.CENTER

        if idx < 3:
            arr = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x_pos + 2.83), Inches(2.45), Inches(0.24), Inches(0.28))
            arr.fill.solid()
            arr.fill.fore_color.rgb = TEXT_MUTED
            arr.line.fill.background()

    add_card(
        s5, 0.6, 4.1, 12.1, 2.6,
        "Key Architectural Innovations",
        [
            "Single-Board Field Node: Combined OV2640 camera + all 3 environmental sensors on ONE AI-Thinker ESP32-CAM (~35% hardware cost savings).",
            "1 GB Raspberry Pi 4B Optimization: Eliminated ~2.5 GB PyTorch/Transformers overhead using INT8 ONNX quantization (~90 MB runtime).",
            "Dual-Node / Dual-Pi Scalability: Dashboard connects simultaneously to two independent Raspberry Pi gateways via Node 1 / Node 2 switcher.",
            "Resilient Offline Edge Operation: All AI inference, fusion, and SQLite logging run locally on the Pi even if internet drops.",
        ],
        accent=ACCENT_BLUE,
    )

    # ---------------- SLIDE 6: HARDWARE DESIGN ----------------
    s6 = prs.slides.add_slide(blank)
    set_slide_bg(s6)
    add_header(s6, "5. Hardware Design & Single-Board Pinout", "Integrating OV2640 + DHT22 + MQ-2 + IR Flame onto one AI-Thinker ESP32-CAM", 6)

    add_table(
        s6, 0.6, 1.35, 7.6, 3.6,
        ["Component", "Pin", "ESP32-CAM", "Power", "Engineering Note"],
        [
            ["DHT22 / DHT11", "DATA", "GPIO 14", "3.3V", "Digital 1-wire (no SD card inserted)"],
            ["IR Flame Sensor", "DOUT", "GPIO 15", "3.3V", "Active LOW flame trigger"],
            ["MQ-2 Gas/Smoke", "AOUT", "GPIO 13", "5.0V", "ADC2_CH4 sampled during 30 ms WIFI_OFF"],
            ["OV2640 Camera", "CSI", "Dedicated", "3.3V", "QVGA JPEG via 4 MB PSRAM"],
        ],
        col_widths=[1.5, 0.8, 1.2, 0.8, 3.3],
    )

    add_card(
        s6, 8.5, 1.35, 4.2, 3.6,
        "ADC2 + Wi-Fi Solution",
        [
            "OV2640 uses ADC1 pins, leaving only ADC2 pins free.",
            "ESP32 blocks ADC2 analogRead() while Wi-Fi is active.",
            "Firmware pauses Wi-Fi for 30 ms every 10s, averages 5 MQ-2 samples, reconnects, and POSTs JSON + JPEG.",
        ],
        accent=ACCENT_ORANGE,
    )

    add_card(
        s6, 0.6, 5.2, 12.1, 1.55,
        "Prototype Bill of Materials (Per Node)",
        [
            "AI-Thinker ESP32-CAM + OV2640 (PKR 1,600) + MB USB Shield (PKR 500) + DHT22 (PKR 850) + MQ-2 (PKR 550) + IR Flame (PKR 250) + Breadboard/Jumpers (PKR 700) + Raspberry Pi 4B (PKR 18,500) = PKR 22,950 (<= PKR 25,000 target).",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 7: AI MODELS (ML + CV) ----------------
    s7 = prs.slides.add_slide(blank)
    set_slide_bg(s7)
    add_header(s7, "6. Edge AI Models: Sensor ML & INT8 Vision", "Lightweight ONNX Runtime inference engineered for 1 GB RAM edge hardware", 7)

    add_card(
        s7, 0.6, 1.35, 5.9, 5.3,
        "Sensor Classifier (packages/ml-classifier)",
        [
            "Dataset: Algerian Forest Fires (243 cleaned records, 4 risk tiers: Safe, Warning, High Risk, Fire Detected).",
            "Feature Engineering: Temperature, RH, Wind, Rain + synthetic MQ-2 Gas/Smoke + temporal deltas (Delta_Temp, Delta_RH).",
            "Model Selection (5-Fold CV): Random Forest achieved 89.80% test accuracy & 0.8982 macro F1 (vs 87.76% Gradient Boosting).",
            "100% Precision & 0.97 F1 on active Fire Detected class.",
            "Exported via skl2onnx to sensor_classifier.onnx (403.7 KB, max prob diff 0.000001).",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s7, 6.8, 1.35, 5.9, 5.3,
        "Vision Classifier (packages/cv-inference)",
        [
            "Base Model: Pretrained SigLIP2 (prithivMLmods/Forest-Fire-Detection) classifying Fire, Smoke, and Normal.",
            "Problem on 1 GB Pi 4B: PyTorch + Transformers (~2.5 GB) exhausted storage and RAM.",
            "Solution: Exported to ONNX & applied dynamic INT8 quantization -> vision_fire_int8.onnx (82.5 MB).",
            "Runs on pure onnxruntime + numpy + pillow (~90 MB total environment).",
            "GatewayVisionService throttles frame inference (5s interval) with latency logging and caching.",
        ],
        accent=ACCENT_BLUE,
    )

    # ---------------- SLIDE 8: WEATHER & SATELLITE NDVI ----------------
    s8 = prs.slides.add_slide(blank)
    set_slide_bg(s8)
    add_header(s8, "7. Weather FWI & Satellite NDVI Risk Mapping", "Contextualizing ground detections with atmospheric spread & dry biomass fuel", 8)

    add_card(
        s8, 0.6, 1.35, 5.9, 5.3,
        "Meteorological Spread Service",
        [
            "Queries OpenWeatherMap live API for node GPS coordinates with 15-minute in-memory TTL cache.",
            "Computes normalized weather_score [0.0, 1.0] based on Canadian Fire Weather Index (FWI) principles:",
            "  - Thermal dryness index (high temp + low RH).",
            "  - Wind-driven spread multiplier.",
            "  - Rainfall suppression factor.",
            "Hot/dry/windy conditions score >= 0.70; rainy conditions score <= 0.15.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s8, 6.8, 1.35, 5.9, 5.3,
        "Sentinel-2 NDVI Deforestation Layer",
        [
            "Formula: NDVI = (B8_NIR - B4_Red) / (B8_NIR + B4_Red).",
            "Classifies terrain into 5 flammability tiers [0.10 - 0.85] (dense forest -> dry scrub/deforested ridge).",
            "Generated 390-cell spatial cache covering Margalla Hills National Park (33.7431 N, 73.0232 E).",
            "Haversine nearest-node lookup runs in 0.161 ms mean latency.",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 9: ADAPTIVE FUSION ENGINE ----------------
    s9 = prs.slides.add_slide(blank)
    set_slide_bg(s9)
    add_header(s9, "8. Adaptive Multi-Modal Fusion Engine", "Dynamic context-aware weighting, rain suppression, and safety overrides", 9)

    add_card(
        s9, 0.6, 1.35, 12.1, 1.55,
        "Core Mathematical Formulation",
        [
            "Confidence = (W_S x S_sensor) + (W_V x S_vision) + (W_W x S_weather) + (W_D x S_deforest)   ->   Tiers: Safe | Warning | High Risk | Fire Detected",
        ],
        accent=ACCENT_AMBER,
    )

    add_card(
        s9, 0.6, 3.15, 3.8, 3.5,
        "Daylight Mode (Default)",
        [
            "Active 05:00 - 20:00.",
            "Weights: 40% Sensor, 30% Vision, 20% Weather, 10% NDVI.",
            "Cross-checks solar glare spikes on camera against normal gas/temp readings.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s9, 4.75, 3.15, 3.8, 3.5,
        "Nighttime Adaptation",
        [
            "Active 20:00 - 05:00 when cameras cannot see smoke.",
            "Shifts weights to: 60% Sensor, 10% Vision, 20% Weather, 10% NDVI.",
            "Detects smoldering night fires via gas + dT/dt alone.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s9, 8.9, 3.15, 3.8, 3.5,
        "Rain & Flame Overrides",
        [
            "Rain >= 5.0 mm: Dampens hazy optical smoke false alarms.",
            "IR Flame == True OR Vision Flame >= 90%: Deterministic override forces >= 92% Confidence (Fire Detected).",
        ],
        accent=ACCENT_GREEN,
    )

    # ---------------- SLIDE 10: DASHBOARD & ALERTING ----------------
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10)
    add_header(s10, "9. Vercel GIS Dashboard, SQLite & Alerting", "Real-time situational awareness across dual Raspberry Pi gateways", 10)

    add_card(
        s10, 0.6, 1.35, 5.9, 2.55,
        "Interactive Leaflet GIS & NDVI Map",
        [
            "Centered on Margalla Hills with Sentinel-2 NDVI grid overlay.",
            "Live markers for Node 1 & Node 2 with dynamic threat radius circles (250 m Safe -> 700 m Fire Detected).",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s10, 6.8, 1.35, 5.9, 2.55,
        "WebSocket Live Streaming & Dual Feeds",
        [
            "Pushes SENSOR_UPDATE & VISION_UPDATE over /ws/telemetry (with 2s HTTP polling fallback).",
            "Displays Node 1 & Node 2 camera feeds side-by-side + Chart.js live history.",
        ],
        accent=ACCENT_BLUE,
    )
    add_card(
        s10, 0.6, 4.15, 5.9, 2.55,
        "SQLite Persistence (telemetry.db)",
        [
            "Indexed tables for telemetry history & dispatched alerts.",
            "Supports /api/v1/telemetry/db-history & /api/v1/alerts/history queries.",
        ],
        accent=ACCENT_AMBER,
    )
    add_card(
        s10, 6.8, 4.15, 5.9, 2.55,
        "Automated Emergency Alerting",
        [
            "AlertDispatcher triggers on High Risk / Fire Detected with 60s cooldown.",
            "Sends instant Telegram Bot notifications & webhook POSTs + updates Incident Log.",
        ],
        accent=ACCENT_ORANGE,
    )

    # ---------------- SLIDE 11: RESULTS & BENCHMARKS ----------------
    s11 = prs.slides.add_slide(blank)
    set_slide_bg(s11)
    add_header(s11, "10. Experimental Results & Benchmarking", "100-scenario validation suite + 23 automated unit/integration tests passing", 11)

    s11.shapes.add_picture(str(chart_comp), Inches(0.55), Inches(1.3), width=Inches(6.5))
    s11.shapes.add_picture(str(chart_far), Inches(7.25), Inches(1.3), width=Inches(5.5))

    add_table(
        s11, 0.55, 5.15, 12.2, 1.7,
        ["Metric / Latency", "Multi-Modal Result", "Baseline Comparison", "Target Met?"],
        [
            ["Detection Accuracy & F1", "98.0% Acc | 0.9722 F1 (TP=35, TN=63, FP=2, FN=0)", "Sensor: 35.0% | Vision: 75.0%", "Yes (>= 95%)"],
            ["False Alarm Rate & Recall", "3.08% FAR | 100.0% Recall (0 missed fires)", "Sensor FAR: 100% | Vision FN: 15", "Yes (<= 5% FAR)"],
            ["Gateway Pipeline Latency", "51.54 ms mean (47.54 ms median, 76.78 ms P95)", "NDVI: 0.16 ms | Fusion: 0.02 ms", "Yes (<= 100 ms)"],
        ],
        col_widths=[2.6, 4.4, 3.4, 1.8],
    )

    # ---------------- SLIDE 12: CONCLUSION & FUTURE WORK ----------------
    s12 = prs.slides.add_slide(blank)
    set_slide_bg(s12)
    add_header(s12, "11. Conclusion, Limitations & Future Work", "Summary of contributions and roadmap for field-scale forestry deployment", 12)

    add_card(
        s12, 0.6, 1.35, 5.9, 2.55,
        "Key Achievements",
        [
            "Built complete end-to-end system (ESP32-CAM -> Pi 4B -> Vercel GIS).",
            "Achieved 98.0% accuracy, 100.0% recall, and 3.08% FAR across 100 edge-case scenarios.",
            "Quantized models to ONNX so 1 GB Raspberry Pi 4B runs full AI locally.",
        ],
        accent=ACCENT_GREEN,
    )
    add_card(
        s12, 6.8, 1.35, 5.9, 2.55,
        "Known Limitations",
        [
            "30 ms Wi-Fi pause every 10s required for ADC2 MQ-2 sampling.",
            "2.4 GHz Wi-Fi range limits outdoor node-to-gateway distance.",
            "Margalla Hills NDVI layer uses cached Sentinel-2 data unless refreshed via GEE.",
        ],
        accent=ACCENT_ORANGE,
    )
    add_card(
        s12, 0.6, 4.15, 12.1, 2.55,
        "Future Work & Commercialization",
        [
            "LoRaWAN Mesh Networking (SX1278) to cover multi-kilometer forest ridges back to one gateway.",
            "Solar + LiFePO4 + IP65 Weatherproof Enclosures & automated weekly Google Earth Engine NDVI sync.",
            "Thermal IR array fusion (MLX90640) and autonomous drone dispatch integration for CDA / Forestry authorities.",
            "Thank You!  —  Questions & Live System Demo",
        ],
        accent=ACCENT_BLUE,
    )

    prs.save(str(OUT_PPT))
    print(f"Presentation saved successfully to: {OUT_PPT}")


if __name__ == "__main__":
    build_presentation()
