"""
Real-time Alert Dispatcher & Emergency Incident Notification Service.
Handles rate-limited multi-channel emergency alerts (Console, Webhook, Telegram)
when multi-modal fire risk escalates to Warning, High Risk, or Fire Detected.
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional
import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("edge_gateway.alerts")


class AlertDispatcher:
    def __init__(self, cooldown_seconds: float = 60.0):
        self.cooldown_seconds = cooldown_seconds
        self.last_alert_time: float = 0.0
        self.last_severity_id: int = -1
        self.alert_history: List[Dict[str, Any]] = []

        self.webhook_url = os.getenv("ALERT_WEBHOOK_URL", "").strip()
        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    def should_dispatch_alert(self, tier_id: int) -> bool:
        """Rate-limiting cooldown to avoid flooding alerts."""
        if tier_id < 2:  # Safe and Warning do not trigger push notifications
            return False

        now = time.time()
        # Escalate immediately if severity increases (e.g. from High Risk to Fire Detected)
        if tier_id > self.last_severity_id:
            return True

        if (now - self.last_alert_time) >= self.cooldown_seconds:
            return True

        return False

    def dispatch(
        self,
        fusion_result: Dict[str, Any],
        location: Dict[str, float],
        photo_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Dispatches emergency alert across active channels.
        """
        tier_id = fusion_result.get("tier_id", 0)
        tier_label = fusion_result.get("severity_tier", "Safe")
        tier_badge = fusion_result.get("tier_badge", "🟢")
        conf_pct = round(fusion_result.get("confidence_score", 0.0) * 100, 1)

        lat = location.get("latitude", 33.7431)
        lon = location.get("longitude", 73.0232)

        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        message = (
            f"🔥 [EMERGENCY ALERT] Forest Fire Threat Detected!\n"
            f"Severity: {tier_badge} {tier_label} (Confidence: {conf_pct}%)\n"
            f"Coordinates: {lat:.4f}° N, {lon:.4f}° E\n"
            f"Timestamp: {timestamp_str}\n"
            f"Trigger Overrides: {'Yes (Optical / Sensor)' if fusion_result.get('is_override') else 'No'}"
        )

        channels_notified = ["Console"]
        logger.warning(f"\n========================================\n{message}\n========================================")

        # 1. Webhook dispatch
        if self.webhook_url:
            try:
                payload = {
                    "event": "WILDFIRE_ALERT",
                    "severity": tier_label,
                    "confidence": conf_pct,
                    "latitude": lat,
                    "longitude": lon,
                    "timestamp": timestamp_str,
                    "fusion": fusion_result
                }
                res = requests.post(self.webhook_url, json=payload, timeout=4.0)
                if res.status_code in [200, 201, 204]:
                    channels_notified.append("Webhook")
            except Exception as e:
                logger.error(f"Failed to post alert webhook: {e}")

        # 2. Telegram Bot dispatch
        if self.telegram_bot_token and self.telegram_chat_id:
            try:
                tg_url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
                tg_payload = {
                    "chat_id": self.telegram_chat_id,
                    "text": message,
                    "parse_mode": "Markdown"
                }
                res = requests.post(tg_url, json=tg_payload, timeout=4.0)
                if res.status_code == 200:
                    channels_notified.append("Telegram")
            except Exception as e:
                logger.error(f"Failed to send Telegram alert: {e}")

        now = time.time()
        self.last_alert_time = now
        self.last_severity_id = tier_id

        alert_record = {
            "timestamp": now,
            "timestamp_str": timestamp_str,
            "tier_label": tier_label,
            "tier_badge": tier_badge,
            "confidence_pct": conf_pct,
            "channels": channels_notified,
            "message": message
        }
        self.alert_history.append(alert_record)
        if len(self.alert_history) > 30:
            self.alert_history.pop(0)

        return alert_record


_global_dispatcher: Optional[AlertDispatcher] = None


def get_alert_dispatcher() -> AlertDispatcher:
    global _global_dispatcher
    if _global_dispatcher is None:
        _global_dispatcher = AlertDispatcher()
    return _global_dispatcher
