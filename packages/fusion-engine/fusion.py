"""
Multi-Modal Fire Risk Fusion Engine.
Fuses Sensor Telemetry, Computer Vision, Meteorological Threat,
and Deforestation Risk into a unified early wildfire detection and confidence score.
Supports dynamic external configuration, time-of-day reweighting, and rain adaptation.
"""

import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

logger = logging.getLogger("fusion_engine")

CONFIG_FILE_PATH = Path(__file__).resolve().parent / "fusion_config.json"

DEFAULT_WEIGHT_SENSOR = 0.40
DEFAULT_WEIGHT_VISION = 0.30
DEFAULT_WEIGHT_WEATHER = 0.20
DEFAULT_WEIGHT_DEFORESTATION = 0.10

THRESHOLD_SAFE = 0.30
THRESHOLD_WARNING = 0.60
THRESHOLD_HIGH_RISK = 0.80


class MultiModalFusionEngine:
    """
    Rule-based and weighted fusion engine combining multiple environmental data modalities
    with adaptive contextual reweighting and threshold logic.
    """

    def __init__(
        self,
        config_path: Optional[Union[str, Path]] = None,
        weight_sensor: Optional[float] = None,
        weight_vision: Optional[float] = None,
        weight_weather: Optional[float] = None,
        weight_deforestation: Optional[float] = None,
    ):
        self.config = self._load_config(config_path)

        base_cfg = self.config.get("base_weights", {})
        ws = weight_sensor if weight_sensor is not None else base_cfg.get("sensor", DEFAULT_WEIGHT_SENSOR)
        wv = weight_vision if weight_vision is not None else base_cfg.get("vision", DEFAULT_WEIGHT_VISION)
        ww = weight_weather if weight_weather is not None else base_cfg.get("weather", DEFAULT_WEIGHT_WEATHER)
        wd = weight_deforestation if weight_deforestation is not None else base_cfg.get("deforestation", DEFAULT_WEIGHT_DEFORESTATION)

        total_weight = ws + wv + ww + wd
        if total_weight <= 0:
            raise ValueError("Total fusion weight must be greater than zero.")

        self.w_sensor = ws / total_weight
        self.w_vision = wv / total_weight
        self.w_weather = ww / total_weight
        self.w_deforestation = wd / total_weight

        thresh = self.config.get("thresholds", {})
        self.threshold_safe = thresh.get("safe", THRESHOLD_SAFE)
        self.threshold_warning = thresh.get("warning", THRESHOLD_WARNING)
        self.threshold_high_risk = thresh.get("high_risk", THRESHOLD_HIGH_RISK)

    def _load_config(self, path: Optional[Union[str, Path]]) -> Dict[str, Any]:
        target = Path(path) if path else CONFIG_FILE_PATH
        if target.exists():
            try:
                return json.loads(target.read_text(encoding="utf-8"))
            except Exception as e:
                logger.warning(f"Failed to load fusion config from {target}: {e}. Using defaults.")
        return {
            "base_weights": {
                "sensor": DEFAULT_WEIGHT_SENSOR,
                "vision": DEFAULT_WEIGHT_VISION,
                "weather": DEFAULT_WEIGHT_WEATHER,
                "deforestation": DEFAULT_WEIGHT_DEFORESTATION
            },
            "adaptive_modes": {
                "night_mode": {"enabled": True, "start_hour": 18, "end_hour": 6, "weights": {"sensor": 0.60, "vision": 0.10, "weather": 0.20, "deforestation": 0.10}},
                "heavy_rain_mode": {"enabled": True, "rain_threshold_mm": 2.0, "vision_smoke_suppression_factor": 0.50}
            },
            "thresholds": {"safe": THRESHOLD_SAFE, "warning": THRESHOLD_WARNING, "high_risk": THRESHOLD_HIGH_RISK}
        }

    def map_severity_tier(self, confidence_score: float) -> Tuple[int, str, str]:
        score = float(min(1.0, max(0.0, confidence_score)))
        if score < self.threshold_safe:
            return (0, "Safe", "🟢")
        elif score < self.threshold_warning:
            return (1, "Warning", "🟡")
        elif score < self.threshold_high_risk:
            return (2, "High Risk", "🟠")
        else:
            return (3, "Fire Detected", "🔴")

    def resolve_effective_weights(
        self,
        hour: Optional[int] = None,
        enable_adaptation: bool = True
    ) -> Tuple[Dict[str, float], str]:
        """
        Calculates effective normalized weights based on time-of-day.
        At night (18:00 - 06:00), optical camera smoke detection is impaired in the dark,
        so vision is downweighted and sensor readings are prioritized.
        """
        if not enable_adaptation:
            return {
                "sensor": round(self.w_sensor, 3),
                "vision": round(self.w_vision, 3),
                "weather": round(self.w_weather, 3),
                "deforestation": round(self.w_deforestation, 3)
            }, "Standard Daylight Mode"

        if hour is None:
            hour = datetime.now().hour

        night_cfg = self.config.get("adaptive_modes", {}).get("night_mode", {})
        if night_cfg.get("enabled", False):
            start_h = night_cfg.get("start_hour", 18)
            end_h = night_cfg.get("end_hour", 6)
            is_night = (hour >= start_h) or (hour < end_h)
            if is_night:
                nw = night_cfg.get("weights", {})
                ws = nw.get("sensor", 0.60)
                wv = nw.get("vision", 0.10)
                ww = nw.get("weather", 0.20)
                wd = nw.get("deforestation", 0.10)
                tot = ws + wv + ww + wd
                return {
                    "sensor": round(ws / tot, 3),
                    "vision": round(wv / tot, 3),
                    "weather": round(ww / tot, 3),
                    "deforestation": round(wd / tot, 3)
                }, f"Night Adaptation Active ({hour:02d}:00)"

        return {
            "sensor": round(self.w_sensor, 3),
            "vision": round(self.w_vision, 3),
            "weather": round(self.w_weather, 3),
            "deforestation": round(self.w_deforestation, 3)
        }, "Standard Daylight Mode"

    def compute_fusion_score(
        self,
        sensor_score: float,
        vision_score: float = 0.0,
        weather_score: float = 0.0,
        deforestation_score: float = 0.0,
        flame_override: bool = False,
        vision_flame_confidence: float = 0.0,
        hour: Optional[int] = None,
        rain_mm: float = 0.0,
        enable_adaptation: bool = False  # default False for exact backward compatibility with initial tests
    ) -> Dict[str, Any]:
        """
        Computes multi-modal confidence score with contextual awareness.
        """
        s_sensor = float(min(1.0, max(0.0, sensor_score)))
        s_vision = float(min(1.0, max(0.0, vision_score)))
        s_weather = float(min(1.0, max(0.0, weather_score)))
        s_deforest = float(min(1.0, max(0.0, deforestation_score)))

        # Rain suppression of optical smoke false alarms (fog/mist distinction)
        rain_cfg = self.config.get("adaptive_modes", {}).get("heavy_rain_mode", {})
        rain_suppressed = False
        if enable_adaptation and rain_cfg.get("enabled", True):
            threshold_rain = rain_cfg.get("rain_threshold_mm", 2.0)
            if rain_mm >= threshold_rain and vision_flame_confidence < 0.80:
                s_vision *= rain_cfg.get("vision_smoke_suppression_factor", 0.50)
                rain_suppressed = True

        weights, mode_name = self.resolve_effective_weights(hour=hour, enable_adaptation=enable_adaptation)

        raw_score = (
            (s_sensor * weights["sensor"])
            + (s_vision * weights["vision"])
            + (s_weather * weights["weather"])
            + (s_deforest * weights["deforestation"])
        )

        is_override = False
        overrides_cfg = self.config.get("overrides", {})
        flame_thresh = overrides_cfg.get("optical_flame_confidence_threshold", 0.90)

        if flame_override or (vision_flame_confidence >= flame_thresh) or (s_sensor >= 0.95 and s_vision >= 0.80):
            raw_score = max(raw_score, 0.92)
            is_override = True

        confidence_score = round(float(min(1.0, max(0.0, raw_score))), 4)
        tier_id, tier_label, tier_badge = self.map_severity_tier(confidence_score)

        return {
            "confidence_score": confidence_score,
            "severity_tier": tier_label,
            "tier_badge": tier_badge,
            "tier_id": tier_id,
            "critical_alert": (tier_id >= 2),
            "is_override": is_override,
            "mode": mode_name,
            "rain_suppressed": rain_suppressed,
            "sub_scores": {
                "sensor_score": s_sensor,
                "vision_score": s_vision,
                "weather_score": s_weather,
                "deforestation_score": s_deforest
            },
            "weights": weights,
            "timestamp": time.time()
        }


# Global singleton instance
_default_engine: Optional[MultiModalFusionEngine] = None


def compute_fusion_score(
    sensor_score: float,
    vision_score: float = 0.0,
    weather_score: float = 0.0,
    deforestation_score: float = 0.0,
    flame_override: bool = False,
    vision_flame_confidence: float = 0.0,
    hour: Optional[int] = None,
    rain_mm: float = 0.0,
    enable_adaptation: bool = False
) -> Dict[str, Any]:
    """Convenience functional access."""
    global _default_engine
    if _default_engine is None:
        _default_engine = MultiModalFusionEngine()
    return _default_engine.compute_fusion_score(
        sensor_score=sensor_score,
        vision_score=vision_score,
        weather_score=weather_score,
        deforestation_score=deforestation_score,
        flame_override=flame_override,
        vision_flame_confidence=vision_flame_confidence,
        hour=hour,
        rain_mm=rain_mm,
        enable_adaptation=enable_adaptation
    )
