"""MQTT: telemetry out, expiring override commands in.

Commands: `<base>/controller/cmd/{heater,fan,cover}` with JSON {"value": …, "ttl_s": 900}.
`"value": null` cancels an override. Retained commands are ignored: an old request must never act after a restart.
"""

from __future__ import annotations

import json
import logging
import math
import threading
import time

from .policy import Override

log = logging.getLogger(__name__)

COMMANDS = ("heater", "fan", "cover")


def parse_command(name: str, payload: bytes, now: float, cfg: dict) -> Override | None:
    """Validated Override, or None to cancel. Raises ValueError on a bad command."""
    if name not in COMMANDS:
        raise ValueError(f"unknown command {name}")
    try:
        msg = json.loads(payload.decode())
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ValueError(f"not JSON: {e}") from None
    if not isinstance(msg, dict) or "value" not in msg:
        raise ValueError('expected {"value": ..., "ttl_s": ...}')
    v = msg["value"]
    if v is None:
        return None
    m = cfg["mqtt"]
    ttl = msg.get("ttl_s", m["default_ttl_s"])
    if not isinstance(ttl, (int, float)) or isinstance(ttl, bool) or not 0 < ttl <= m["max_ttl_s"]:
        raise ValueError(f"ttl_s must be 0 < ttl <= {m['max_ttl_s']}")
    if name == "heater":
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100:
            raise ValueError("heater value must be 0..100")
        v = float(v)
    elif name == "fan":
        if v in ("on", "off"):
            v = v == "on"
        if not isinstance(v, bool):
            raise ValueError('fan value must be true/false or "on"/"off"')
    elif v not in ("open", "closed"):
        raise ValueError('cover value must be "open" or "closed"')
    return Override(v, now + float(ttl))


def fmt(value: float) -> str:
    """indi-allsky's MQTT sensor parses float(); 'nan' marks an invalid value."""
    return "nan" if value is None or math.isnan(value) else f"{value:.3f}"


class MqttLink:
    def __init__(self, cfg: dict, clock=time.monotonic):
        import paho.mqtt.client as mqtt

        self.cfg, self._clock = cfg, clock
        self.base = cfg["mqtt"]["base"]
        self._lock = threading.Lock()
        self._overrides: dict[str, Override] = {}
        self.connected = False
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="allsky-controller")
        m = cfg["mqtt"]
        if m["username"]:
            c.username_pw_set(m["username"], m["password"])
        c.will_set(f"{self.base}/controller/online", "0", retain=True)
        c.on_connect, c.on_disconnect, c.on_message = self._on_connect, self._on_disconnect, self._on_message
        c.reconnect_delay_set(1, 30)
        self._c = c
        c.connect_async(m["host"], m["port"], keepalive=30)
        c.loop_start()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("MQTT connect failed: %s", reason_code)
            return
        self.connected = True
        client.subscribe(f"{self.base}/controller/cmd/+")
        client.publish(f"{self.base}/controller/online", "1", retain=True)
        log.info("MQTT connected")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected = False
        log.warning("MQTT disconnected: %s", reason_code)

    def _on_message(self, client, userdata, msg):
        name = msg.topic.rsplit("/", 1)[-1]
        if msg.retain:
            log.warning("ignoring retained command on %s", msg.topic)
            return
        try:
            ov = parse_command(name, msg.payload, self._clock(), self.cfg)
        except ValueError as e:
            log.error("bad command on %s: %s", msg.topic, e)
            return
        with self._lock:
            if ov is None:
                self._overrides.pop(name, None)
            else:
                self._overrides[name] = ov
        log.info("command %s -> %s", name, "cancel" if ov is None else ov)

    def overrides(self) -> dict[str, Override]:
        now = self._clock()
        with self._lock:
            for k in [k for k, o in self._overrides.items() if now >= o.expires]:
                del self._overrides[k]
            return dict(self._overrides)

    def publish(self, sub: str, payload: str, retain: bool = False) -> None:
        self._c.publish(f"{self.base}/{sub}", payload, retain=retain)

    def close(self) -> None:
        try:
            self._c.publish(f"{self.base}/controller/online", "0", retain=True).wait_for_publish(1)
        except Exception:  # noqa: BLE001
            pass
        self._c.loop_stop()
        self._c.disconnect()
