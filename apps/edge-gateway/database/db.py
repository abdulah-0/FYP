"""
Indexed SQLite Database Storage for Edge Gateway Telemetry and Incident Logging.
Replaces plain flat-file logs with structured historical persistence and date-range queries.
"""

import logging
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("edge_gateway.db")

DB_DIR = Path(__file__).resolve().parents[3] / "data"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "telemetry.db"


class TelemetryDatabase:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        conn = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    node_id TEXT NOT NULL,
                    latitude REAL,
                    longitude REAL,
                    temperature_c REAL,
                    humidity_percent REAL,
                    gas_ppm REAL,
                    smoke_ppm REAL,
                    flame_detected INTEGER,
                    battery_voltage_v REAL,
                    battery_percent INTEGER,
                    sensor_score REAL,
                    vision_score REAL,
                    weather_score REAL,
                    deforestation_score REAL,
                    confidence_score REAL,
                    severity_tier TEXT,
                    tier_id INTEGER
                )
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_ts ON telemetry(timestamp DESC)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_node ON telemetry(node_id)")

                cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    severity_tier TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    message TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    status TEXT NOT NULL
                )
                """)
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_ts ON alerts(timestamp DESC)")
        finally:
            conn.close()

    def log_telemetry(
        self,
        node_id: str,
        timestamp: float,
        latitude: float,
        longitude: float,
        telemetry: Dict[str, Any],
        power: Optional[Dict[str, Any]] = None,
        fusion_summary: Optional[Dict[str, Any]] = None
    ) -> int:
        power = power or {}
        fusion_summary = fusion_summary or {}
        sub = fusion_summary.get("sub_scores", {})

        conn = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO telemetry (
                    timestamp, node_id, latitude, longitude,
                    temperature_c, humidity_percent, gas_ppm, smoke_ppm, flame_detected,
                    battery_voltage_v, battery_percent,
                    sensor_score, vision_score, weather_score, deforestation_score,
                    confidence_score, severity_tier, tier_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    timestamp,
                    node_id,
                    latitude,
                    longitude,
                    float(telemetry.get("temperature_c", 0.0)),
                    float(telemetry.get("humidity_percent", 0.0)),
                    float(telemetry.get("gas_ppm", 0.0)),
                    float(telemetry.get("smoke_ppm", 0.0)),
                    1 if telemetry.get("flame_detected", False) else 0,
                    float(power.get("battery_voltage_v", 0.0)),
                    int(power.get("battery_percent", 0)),
                    float(sub.get("sensor_score", 0.0)),
                    float(sub.get("vision_score", 0.0)),
                    float(sub.get("weather_score", 0.0)),
                    float(sub.get("deforestation_score", 0.0)),
                    float(fusion_summary.get("confidence_score", 0.0)),
                    str(fusion_summary.get("severity_tier", "Safe")),
                    int(fusion_summary.get("tier_id", 0))
                ))
                return cursor.lastrowid
        finally:
            conn.close()

    def query_history(
        self,
        limit: int = 50,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM telemetry"
        params: List[Any] = []
        conditions = []

        if start_time is not None:
            conditions.append("timestamp >= ?")
            params.append(start_time)
        if end_time is not None:
            conditions.append("timestamp <= ?")
            params.append(end_time)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()

            results = []
            for r in rows:
                results.append({
                    "id": r["id"],
                    "timestamp": r["timestamp"],
                    "node_id": r["node_id"],
                    "latitude": r["latitude"],
                    "longitude": r["longitude"],
                    "telemetry": {
                        "temperature_c": r["temperature_c"],
                        "humidity_percent": r["humidity_percent"],
                        "gas_ppm": r["gas_ppm"],
                        "smoke_ppm": r["smoke_ppm"],
                        "flame_detected": bool(r["flame_detected"])
                    },
                    "power": {
                        "battery_voltage_v": r["battery_voltage_v"],
                        "battery_percent": r["battery_percent"]
                    },
                    "fusion": {
                        "confidence_score": r["confidence_score"],
                        "severity_tier": r["severity_tier"],
                        "tier_id": r["tier_id"],
                        "sub_scores": {
                            "sensor_score": r["sensor_score"],
                            "vision_score": r["vision_score"],
                            "weather_score": r["weather_score"],
                            "deforestation_score": r["deforestation_score"]
                        }
                    }
                })
            return list(reversed(results))
        finally:
            conn.close()

    def log_alert(
        self,
        severity_tier: str,
        confidence_score: float,
        message: str,
        channel: str = "System",
        status: str = "Dispatched"
    ) -> int:
        conn = self._get_connection()
        try:
            with conn:
                cursor = conn.cursor()
                cursor.execute("""
                INSERT INTO alerts (timestamp, severity_tier, confidence_score, message, channel, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (time.time(), severity_tier, confidence_score, message, channel, status))
                return cursor.lastrowid
        finally:
            conn.close()

    def query_recent_alerts(self, limit: int = 15) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


_global_db: Optional[TelemetryDatabase] = None


def get_db() -> TelemetryDatabase:
    global _global_db
    if _global_db is None:
        _global_db = TelemetryDatabase()
    return _global_db
