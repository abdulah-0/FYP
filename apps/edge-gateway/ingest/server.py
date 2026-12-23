"""
Edge Gateway Telemetry Ingestion & Real-Time Analytics Server.
Receives HTTP POST requests from ESP32 Sensor Nodes and ESP32-CAM nodes,
calculates rate-of-change deltas, runs ML classification, coordinates multi-modal fusion,
manages SQLite database persistence, and broadcasts live streaming telemetry via WebSockets.
"""

import io
import json
import logging
import os
import sys
import time
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile, BackgroundTasks, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# Setup paths to import packages
ingest_dir = str(Path(__file__).resolve().parent)
root_dir = Path(__file__).resolve().parents[3]
ml_pkg_path = str(root_dir / "packages" / "ml-classifier")
cv_pkg_path = str(root_dir / "packages" / "cv-inference")
gateway_inference_path = str(Path(__file__).resolve().parents[1] / "inference")
gateway_fusion_path = str(Path(__file__).resolve().parents[1] / "fusion")
fusion_pkg_path = str(root_dir / "packages" / "fusion-engine")
deforest_pkg_path = str(root_dir / "packages" / "deforestation")
db_pkg_path = str(Path(__file__).resolve().parents[1] / "database")
alerts_pkg_path = str(Path(__file__).resolve().parents[1] / "alerts")

for p in [ingest_dir, ml_pkg_path, cv_pkg_path, gateway_inference_path, gateway_fusion_path, fusion_pkg_path, deforest_pkg_path, db_pkg_path, alerts_pkg_path]:
    if p not in sys.path:
        sys.path.insert(0, p)

from models import IngestCameraResponse, IngestSensorResponse, SensorTelemetryPayload
from predict import SensorFireClassifier
from vision_service import GatewayVisionService
from fusion_manager import get_gateway_fusion_manager
from db import get_db
from notifier import get_alert_dispatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("edge_gateway.server")

app = FastAPI(
    title="Forest Fire Guardian - Edge Gateway Ingest API",
    description="Edge gateway ingestion service for ESP32 and ESP32-CAM nodes with multi-modal fusion, SQLite persistence, and WebSockets.",
    version="2.0.0"
)

# Enable CORS for external dashboards
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory sliding buffer for telemetry
MAX_HISTORY_LEN = 100
telemetry_history: deque = deque(maxlen=MAX_HISTORY_LEN)

# Cached latest readings
latest_sensor_telemetry: Optional[Dict[str, Any]] = None
latest_vision_telemetry: Optional[Dict[str, Any]] = None

# Node-specific state tracking for deltas
node_previous_readings: Dict[str, Dict[str, Any]] = {}

# Singletons
_sensor_classifier: Optional[SensorFireClassifier] = None
_vision_service: Optional[GatewayVisionService] = None

# Active WebSocket connections
active_websockets: List[WebSocket] = []


def get_sensor_classifier() -> SensorFireClassifier:
    global _sensor_classifier
    if _sensor_classifier is None:
        _sensor_classifier = SensorFireClassifier()
    return _sensor_classifier


def get_vision_service() -> GatewayVisionService:
    global _vision_service
    if _vision_service is None:
        _vision_service = GatewayVisionService(min_inference_interval_sec=5.0)
    return _vision_service


async def broadcast_ws_telemetry(data: Dict[str, Any]):
    """Broadcasts live telemetry payload to all connected WebSockets."""
    if not active_websockets:
        return
    disconnected = []
    for ws in list(active_websockets):
        try:
            await ws.send_json(data)
        except Exception:
            disconnected.append(ws)
    for dead_ws in disconnected:
        if dead_ws in active_websockets:
            active_websockets.remove(dead_ws)


def schedule_ws_broadcast(background_tasks: BackgroundTasks, data: Dict[str, Any]):
    """Safely queues WebSocket broadcast only if clients are connected."""
    if not active_websockets:
        return
    import asyncio
    try:
        asyncio.create_task(broadcast_ws_telemetry(data))
    except Exception:
        pass


RAW_DATA_DIR = root_dir / "data" / "raw"
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
TELEMETRY_LOG_FILE = RAW_DATA_DIR / "sensor_telemetry.jsonl"
FRAME_STORE_DIR = RAW_DATA_DIR / "camera_frames"
FRAME_STORE_DIR.mkdir(parents=True, exist_ok=True)


def append_sensor_log(record: Dict[str, Any]):
    """Appends sensor record to flat jsonl and logs to SQLite database."""
    try:
        with open(TELEMETRY_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except Exception as e:
        logger.error(f"Failed to append sensor telemetry log: {e}")

    try:
        db = get_db()
        db.log_telemetry(
            node_id=record.get("node_id", "UNKNOWN"),
            timestamp=record.get("timestamp", time.time()),
            latitude=record.get("latitude", 33.7431),
            longitude=record.get("longitude", 73.0232),
            telemetry=record.get("telemetry", {}),
            power=record.get("power", {})
        )
    except Exception as e:
        logger.error(f"Failed to log telemetry into SQLite DB: {e}")


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "healthy",
        "service": "Forest Fire Guardian Edge Gateway",
        "version": "2.0.0",
        "uptime_sec": round(time.time() - SERVER_START_TIME, 1),
        "history_buffer_len": len(telemetry_history),
        "active_nodes": list(node_previous_readings.keys()),
        "active_ws_clients": len(active_websockets)
    }


@app.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint providing real-time streaming telemetry push directly to clients.
    """
    await websocket.accept()
    active_websockets.append(websocket)
    try:
        # Send current state snapshot immediately on connection
        snapshot = {
            "type": "SNAPSHOT",
            "sensor": latest_sensor_telemetry,
            "vision": latest_vision_telemetry,
            "fusion": get_live_fusion_score()
        }
        await websocket.send_json(snapshot)

        while True:
            # Keep socket open and receive any ping/commands from client
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        if websocket in active_websockets:
            active_websockets.remove(websocket)
    except Exception as e:
        logger.warning(f"WebSocket client error: {e}")
        if websocket in active_websockets:
            active_websockets.remove(websocket)


@app.post("/api/v1/telemetry/sensor", response_model=IngestSensorResponse)
async def ingest_sensor_telemetry(payload: SensorTelemetryPayload, background_tasks: BackgroundTasks):
    """
    Ingests JSON sensor telemetry from ESP32 node, computes temporal deltas,
    runs ML fire classifier inference, and broadcasts to WebSockets.
    """
    global latest_sensor_telemetry
    node_id = payload.node_id
    t = payload.telemetry
    p = payload.power

    delta_temp = 0.0
    delta_rh = 0.0
    if node_id in node_previous_readings:
        prev = node_previous_readings[node_id]
        delta_temp = round(t.temperature_c - prev["temperature_c"], 2)
        delta_rh = round(t.humidity_percent - prev["humidity_percent"], 2)

    node_previous_readings[node_id] = {
        "temperature_c": t.temperature_c,
        "humidity_percent": t.humidity_percent,
        "timestamp": time.time()
    }

    classifier = get_sensor_classifier()
    prediction = classifier.predict_reading(
        temperature=t.temperature_c,
        rh=t.humidity_percent,
        gas_ppm=t.gas_ppm,
        smoke_ppm=t.smoke_ppm,
        delta_temp=delta_temp,
        delta_rh=delta_rh
    )

    if t.flame_detected:
        prediction["tier_id"] = 3
        prediction["tier_label"] = "Fire Detected"
        prediction["sensor_score"] = max(prediction["sensor_score"], 0.95)

    record = {
        "timestamp": time.time(),
        "node_id": node_id,
        "seq": payload.seq,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "telemetry": t.model_dump(),
        "power": p.model_dump(),
        "delta_temp": delta_temp,
        "delta_rh": delta_rh,
        "prediction": prediction
    }

    latest_sensor_telemetry = record
    telemetry_history.append(record)
    background_tasks.add_task(append_sensor_log, record)

    # Compute fusion update and broadcast via WebSocket
    fusion_score = get_live_fusion_score()
    logger.info(
        f"[SENSOR INGEST] node={node_id} seq={payload.seq} | "
        f"Temp={t.temperature_c:.1f}C (dT={delta_temp:+.2f}) | "
        f"RH={t.humidity_percent:.1f}% (dRH={delta_rh:+.2f}) | "
        f"Gas={t.gas_ppm:.1f}ppm Smoke={t.smoke_ppm:.1f}ppm Flame={t.flame_detected} | "
        f"ML={prediction['tier_label']} (score={prediction['sensor_score']:.3f}) | "
        f"Fusion={fusion_score.get('severity_tier')} ({fusion_score.get('confidence_score', 0.0)*100:.1f}%)"
    )
    schedule_ws_broadcast(background_tasks, {
        "type": "SENSOR_UPDATE",
        "record": record,
        "fusion": fusion_score
    })

    return IngestSensorResponse(
        node_id=node_id,
        seq=payload.seq,
        sensor_score=prediction["sensor_score"],
        predicted_tier_id=prediction["tier_id"],
        predicted_tier_label=prediction["tier_label"],
        probabilities=prediction["probabilities"],
        delta_temp=delta_temp,
        delta_rh=delta_rh,
        processed_timestamp=time.time()
    )


@app.post("/api/v1/telemetry/camera/frame")
async def ingest_camera_frame(
    request: Request,
    background_tasks: BackgroundTasks,
    x_node_id: Optional[str] = Header(None, alias="X-Node-ID"),
    x_frame_index: Optional[str] = Header(None, alias="X-Frame-Index")
):
    """
    Ingests camera frame from ESP32-CAM node, supporting both raw binary JPEG stream
    (with X-Node-ID headers) and multipart form-data uploads. Runs vision inference,
    stores frame, and broadcasts live updates.
    """
    global latest_vision_telemetry
    content_type = request.headers.get("content-type", "")

    node_id = x_node_id or "ESP32_CAM_01"
    contents = b""

    if "multipart/form-data" in content_type:
        form = await request.form()
        uploaded_file = form.get("frame")
        if uploaded_file and hasattr(uploaded_file, "read"):
            contents = await uploaded_file.read()
        node_id = form.get("node_id", node_id)
    else:
        contents = await request.body()

    if not contents:
        raise HTTPException(status_code=400, detail="Empty image frame received.")

    frame_path = FRAME_STORE_DIR / f"{node_id}_latest.jpg"
    with open(frame_path, "wb") as f:
        f.write(contents)

    local_latest_jpg = Path(__file__).resolve().parent / "latest_frame.jpg"
    tmp_latest_jpg = Path(__file__).resolve().parent / "latest_frame.tmp.jpg"
    with open(tmp_latest_jpg, "wb") as f:
        f.write(contents)
    os.replace(tmp_latest_jpg, local_latest_jpg)

    vision_service = get_vision_service()
    classification = vision_service.process_frame(contents)

    record = {
        "timestamp": time.time(),
        "node_id": node_id,
        "frame_index": x_frame_index,
        "predicted_label": classification["predicted_label"],
        "confidence": classification["confidence"],
        "probabilities": classification["probabilities"],
        "vision_score": classification["vision_score"],
        "latency_ms": classification["latency_ms"],
        "frame_size_bytes": len(contents),
        "is_cached": classification.get("is_cached", False)
    }

    latest_vision_telemetry = record

    fusion_score = get_live_fusion_score()
    logger.info(
        f"[CAMERA INGEST] node={node_id} frame={x_frame_index} size={len(contents)}B | "
        f"Label={record['predicted_label']} ({record['confidence']*100:.1f}%) | "
        f"VisionScore={record['vision_score']:.3f} | Latency={record['latency_ms']}ms | "
        f"Cached={record['is_cached']} | "
        f"Fusion={fusion_score.get('severity_tier')} ({fusion_score.get('confidence_score', 0.0)*100:.1f}%)"
    )
    schedule_ws_broadcast(background_tasks, {
        "type": "VISION_UPDATE",
        "vision": record,
        "fusion": fusion_score
    })

    return {
        "status": "success",
        "node_id": node_id,
        "predicted_label": classification["predicted_label"],
        "confidence": classification["confidence"],
        "probabilities": classification["probabilities"],
        "vision_score": classification["vision_score"],
        "latency_ms": classification["latency_ms"],
        "processed_timestamp": time.time(),
        "frame_saved": True
    }


@app.get("/api/v1/telemetry/camera/latest_image")
def get_latest_camera_image():
    """Returns the latest captured JPEG frame."""
    latest_img = Path(__file__).resolve().parent / "latest_frame.jpg"
    if latest_img.exists():
        return FileResponse(str(latest_img), media_type="image/jpeg")
    return JSONResponse(status_code=404, content={"message": "No camera frames received yet."})


@app.get("/api/v1/telemetry/latest")
def get_latest_telemetry():
    return {
        "sensor": latest_sensor_telemetry,
        "vision": latest_vision_telemetry,
        "timestamp": time.time()
    }


@app.get("/api/v1/telemetry/history")
def get_telemetry_history(limit: int = 50):
    limit = min(max(1, limit), MAX_HISTORY_LEN)
    history_list = list(telemetry_history)
    return {
        "total": len(history_list),
        "limit": limit,
        "records": history_list[-limit:]
    }


@app.get("/api/v1/telemetry/db-history")
def get_database_telemetry_history(
    limit: int = 50,
    start_time: Optional[float] = None,
    end_time: Optional[float] = None
):
    """Queries indexed SQLite database for historical telemetry snapshots."""
    db = get_db()
    records = db.query_history(limit=limit, start_time=start_time, end_time=end_time)
    return {
        "count": len(records),
        "limit": limit,
        "records": records
    }


@app.get("/api/v1/alerts/history")
def get_recent_alerts(limit: int = 20):
    """Returns recent emergency alerts from SQLite database."""
    db = get_db()
    alerts = db.query_recent_alerts(limit=limit)
    return {
        "total": len(alerts),
        "alerts": alerts
    }


@app.get("/api/v1/fusion/score")
def get_live_fusion_score():
    """
    Computes real-time multi-modal fire risk score combining IoT telemetry,
    camera vision inference, ambient weather, and satellite deforestation layer.
    """
    manager = get_gateway_fusion_manager()

    s_score = 0.0
    lat = manager.default_lat
    lon = manager.default_lon
    flame_detected = False

    if latest_sensor_telemetry is not None:
        pred = latest_sensor_telemetry.get("prediction", {})
        s_score = float(pred.get("sensor_score", 0.0))
        lat = latest_sensor_telemetry.get("latitude", lat)
        lon = latest_sensor_telemetry.get("longitude", lon)
        flame_detected = latest_sensor_telemetry.get("telemetry", {}).get("flame_detected", False)

    v_score = 0.0
    v_conf = 0.0
    if latest_vision_telemetry is not None:
        v_score = float(latest_vision_telemetry.get("vision_score", 0.0))
        if latest_vision_telemetry.get("predicted_label") == "Fire":
            v_conf = float(latest_vision_telemetry.get("confidence", 0.0))

    assessment = manager.evaluate_live_risk(
        sensor_score=s_score,
        vision_score=v_score,
        lat=lat,
        lon=lon,
        flame_detected=flame_detected,
        vision_confidence=v_conf
    )
    return assessment


dashboard_dir = root_dir / "apps" / "dashboard"
if dashboard_dir.exists():
    app.mount("/dashboard", StaticFiles(directory=str(dashboard_dir), html=True), name="dashboard")


@app.get("/")
def root_redirect():
    index_file = dashboard_dir / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "Forest Fire Guardian Edge Gateway API is running. Dashboard available at /dashboard."}


SERVER_START_TIME = time.time()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
