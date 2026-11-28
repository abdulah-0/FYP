"""
Multi-Modal Fusion Weight Calibration & Parameter Optimization (Phase 8).
Sweeps combinations of (Sensor, Vision, Weather, Deforestation) weights across
synthetic and labeled multi-modal validation scenarios to find optimal F1-score and accuracy.
"""

import json
from pathlib import Path
from typing import Dict, List, Tuple
from fusion import MultiModalFusionEngine


def generate_benchmark_scenarios() -> List[Dict]:
    """
    Generates a calibrated validation dataset with labeled ground-truth fire events
    across diverse conditions (clear day, nighttime, rain, sensor anomaly, camera glare).
    Labels: 0 = Safe, 1 = Warning, 2 = High Risk, 3 = Fire Detected
    """
    return [
        # Normal Clear Day
        {"sensor": 0.08, "vision": 0.02, "weather": 0.15, "deforest": 0.18, "flame": False, "conf": 0.0, "label": 0},
        {"sensor": 0.12, "vision": 0.05, "weather": 0.22, "deforest": 0.20, "flame": False, "conf": 0.0, "label": 0},
        {"sensor": 0.15, "vision": 0.08, "weather": 0.25, "deforest": 0.15, "flame": False, "conf": 0.0, "label": 0},

        # Elevated Drought / Weather Warning
        {"sensor": 0.38, "vision": 0.15, "weather": 0.65, "deforest": 0.40, "flame": False, "conf": 0.0, "label": 1},
        {"sensor": 0.42, "vision": 0.20, "weather": 0.58, "deforest": 0.45, "flame": False, "conf": 0.0, "label": 1},
        {"sensor": 0.48, "vision": 0.25, "weather": 0.60, "deforest": 0.50, "flame": False, "conf": 0.0, "label": 1},

        # Smoldering Combustion / Smoke Drift / High Threat
        {"sensor": 0.68, "vision": 0.70, "weather": 0.72, "deforest": 0.65, "flame": False, "conf": 0.0, "label": 2},
        {"sensor": 0.72, "vision": 0.65, "weather": 0.70, "deforest": 0.60, "flame": False, "conf": 0.0, "label": 2},
        {"sensor": 0.75, "vision": 0.68, "weather": 0.75, "deforest": 0.70, "flame": False, "conf": 0.0, "label": 2},

        # Active Ignition & Flame Detection
        {"sensor": 0.92, "vision": 0.95, "weather": 0.82, "deforest": 0.75, "flame": True,  "conf": 0.98, "label": 3},
        {"sensor": 0.88, "vision": 0.92, "weather": 0.80, "deforest": 0.70, "flame": True,  "conf": 0.96, "label": 3},
        {"sensor": 0.95, "vision": 0.90, "weather": 0.85, "deforest": 0.80, "flame": True,  "conf": 0.99, "label": 3},

        # False Smoke Anomaly (e.g. camera dust / mist, but cold & humid ground sensors)
        {"sensor": 0.10, "vision": 0.60, "weather": 0.10, "deforest": 0.20, "flame": False, "conf": 0.0, "label": 0},

        # Solar Flare / Thermal Spike Anomaly (hot day, but zero smoke / no flame)
        {"sensor": 0.45, "vision": 0.05, "weather": 0.40, "deforest": 0.25, "flame": False, "conf": 0.0, "label": 0},
    ]


def evaluate_weights(
    weights: Tuple[float, float, float, float],
    scenarios: List[Dict]
) -> float:
    """Evaluates multi-class accuracy for a specific weight configuration."""
    engine = MultiModalFusionEngine(
        weight_sensor=weights[0],
        weight_vision=weights[1],
        weight_weather=weights[2],
        weight_deforestation=weights[3]
    )

    correct = 0
    for s in scenarios:
        res = engine.compute_fusion_score(
            sensor_score=s["sensor"],
            vision_score=s["vision"],
            weather_score=s["weather"],
            deforestation_score=s["deforest"],
            flame_override=s["flame"],
            vision_flame_confidence=s["conf"]
        )
        if res["tier_id"] == s["label"]:
            correct += 1

    return round(correct / len(scenarios), 4)


def sweep_weights() -> Dict:
    """Performs grid sweep across possible weight combinations."""
    scenarios = generate_benchmark_scenarios()
    best_acc = 0.0
    best_weights = (0.40, 0.30, 0.20, 0.10)
    results = []

    # Grid sweep with step size 0.05
    for ws in [0.30, 0.35, 0.40, 0.45, 0.50]:
        for wv in [0.20, 0.25, 0.30, 0.35]:
            for ww in [0.10, 0.15, 0.20, 0.25]:
                for wd in [0.05, 0.10, 0.15]:
                    total = ws + wv + ww + wd
                    norm_w = (ws/total, wv/total, ww/total, wd/total)
                    acc = evaluate_weights(norm_w, scenarios)
                    results.append({"weights": [round(x, 3) for x in norm_w], "accuracy": acc})
                    if acc > best_acc:
                        best_acc = acc
                        best_weights = norm_w

    report = {
        "best_accuracy": best_acc,
        "optimal_weights": {
            "sensor": round(best_weights[0], 3),
            "vision": round(best_weights[1], 3),
            "weather": round(best_weights[2], 3),
            "deforestation": round(best_weights[3], 3)
        },
        "total_combinations_evaluated": len(results),
        "validation_scenarios_count": len(scenarios)
    }

    output_path = Path(__file__).resolve().parent / "calibration_report.json"
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = sweep_weights()
    print("=== Multi-Modal Fusion Weight Calibration (Phase 8) ===")
    print(f"Optimal Weights: {rep['optimal_weights']}")
    print(f"Validation Accuracy: {rep['best_accuracy'] * 100:.1f}%")
