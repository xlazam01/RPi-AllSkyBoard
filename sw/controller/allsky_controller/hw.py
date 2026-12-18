"""Board I/O on the Pi 5: GPIO lines (libgpiod v2), hardware PWM (sysfs), fan tach, CPU temperature.

`FakeBoard` has the same interface and only records calls: used by tests and by --dry-run before the board exists.
"""

from __future__ import annotations

import glob
import logging
import math
import os
import threading
import time
from collections import deque
from pathlib import Path

log = logging.getLogger(__name__)


def cpu_temp_c() -> float:
    try:
        return int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000.0
    except (OSError, ValueError):
        return math.nan


class PwmChannel:
    """One sysfs PWM channel. Period first, then duty (duty must never exceed period)."""

    def __init__(self, chip_dir: Path, channel: int):
        self.dir = chip_dir / f"pwm{channel}"
        if not self.dir.exists():
            (chip_dir / "export").write_text(str(channel))
        for _ in range(50):  # udev fixes the permissions shortly after export
            if os.access(self.dir / "period", os.W_OK):
                break
            time.sleep(0.02)
        self.period_ns = 0

    def _w(self, name: str, value: int) -> None:
        (self.dir / name).write_text(str(int(value)))

    def set(self, period_ns: int, duty_ns: int) -> None:
        duty_ns = max(0, min(int(duty_ns), int(period_ns)))
        if period_ns != self.period_ns:
            self._w("duty_cycle", 0)
            self._w("period", period_ns)
            self.period_ns = period_ns
        self._w("duty_cycle", duty_ns)
        self._w("enable", 1)

    def off(self) -> None:
        try:
            self._w("duty_cycle", 0)
            self._w("enable", 0)
        except OSError:
            pass


def find_pwm_chip(setting: str) -> Path:
    if setting != "auto":
        return Path(setting)
    # RP1 PWM0 (1f00098000) carries GPIO18/19 as channels 2/3 once the pwm-2chan overlay is set.
    # Not PWM1 (1f0009c000): that one drives the Pi 5's own cooling fan on channel 3.
    for chip in sorted(glob.glob("/sys/class/pwm/pwmchip*")):
        if "1f00098000.pwm" in os.path.realpath(chip):
            return Path(chip)
    raise OSError("RP1 PWM0 chip (1f00098000.pwm) not found (is the pwm-2chan overlay set?)")


class TachCounter:
    """Counts tach edges in a background thread and gives RPM over a sliding window."""

    def __init__(self, request, line: int, pulses_per_rev: int, window_s: float = 3.0):
        self._req, self._line, self._ppr, self._window = request, line, pulses_per_rev, window_s
        self._edges: deque[float] = deque()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._started = time.monotonic()
        self._thread = threading.Thread(target=self._run, name="tach", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            if self._req.wait_edge_events(0.5):
                now = time.monotonic()
                n = len(self._req.read_edge_events())
                with self._lock:
                    self._edges.extend([now] * n)

    def rpm(self) -> float:
        now = time.monotonic()
        if now - self._started < self._window:
            return math.nan
        with self._lock:
            while self._edges and self._edges[0] < now - self._window:
                self._edges.popleft()
            n = len(self._edges)
        return n / self._ppr / self._window * 60.0

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2)


class Board:
    """Real hardware. Every output starts off; close() turns them off again before releasing the lines."""

    def __init__(self, cfg: dict):
        import gpiod
        from gpiod.line import Bias, Direction, Edge, Value

        self._Value = Value
        g, p = cfg["gpio"], cfg["pwm"]
        self.cfg = cfg
        path = self._find_chip(gpiod, g["chip_label"])
        out = gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value.INACTIVE)
        self._hb, self._fan = g["heartbeat"], g["fan_request"]
        self._out = gpiod.request_lines(path, consumer="allsky-controller",
                                        config={self._hb: out, self._fan: out})
        tach_req = gpiod.request_lines(
            path, consumer="allsky-controller-tach",
            config={g["fan_tach"]: gpiod.LineSettings(direction=Direction.INPUT, edge_detection=Edge.RISING,
                                                      bias=Bias.DISABLED)})
        self._tach_req = tach_req
        self._tach = TachCounter(tach_req, g["fan_tach"], cfg["fan"]["pulses_per_rev"])
        chip = find_pwm_chip(p["chip"])
        self._heater = PwmChannel(chip, p["heater_channel"])
        self._servo = PwmChannel(chip, p["servo_channel"])
        self._heater.off()
        self._servo.off()

    @staticmethod
    def _find_chip(gpiod, label: str) -> str:
        for path in sorted(glob.glob("/dev/gpiochip*")):
            with gpiod.Chip(path) as c:
                if c.get_info().label == label:
                    return path
        raise OSError(f"GPIO chip '{label}' not found")

    def set_heartbeat(self, level: bool) -> None:
        self._out.set_value(self._hb, self._Value.ACTIVE if level else self._Value.INACTIVE)

    def set_fan(self, on: bool) -> None:
        self._out.set_value(self._fan, self._Value.ACTIVE if on else self._Value.INACTIVE)

    def set_heater(self, duty_pct: float) -> None:
        if duty_pct <= 0:
            self._heater.off()
        else:
            period = self.cfg["pwm"]["heater_period_ns"]
            self._heater.set(period, period * min(duty_pct, 100.0) / 100.0)

    def set_servo_us(self, pulse_us: int | None) -> None:
        if pulse_us is None:
            self._servo.off()
        else:
            self._servo.set(self.cfg["cover"]["period_us"] * 1000, pulse_us * 1000)

    def fan_rpm(self) -> float:
        return self._tach.rpm()

    def cpu_temp(self) -> float:
        return cpu_temp_c()

    def close(self) -> None:
        for f in (lambda: self.set_fan(False), self._heater.off, self._servo.off,
                  lambda: self.set_heartbeat(False)):
            try:
                f()
            except Exception:  # noqa: BLE001 - best effort on the way out
                log.exception("output off failed")
        self._tach.stop()
        self._tach_req.release()
        self._out.release()


class FakeBoard:
    """Records outputs instead of driving them. `rpm` and `cpu` can be set by tests."""

    def __init__(self, cfg: dict | None = None):
        self.heartbeat = False
        self.heartbeat_edges = 0
        self.fan = False
        self.heater = 0.0
        self.servo_us: int | None = None
        self.rpm = math.nan
        self.cpu = math.nan
        self.closed = False

    def set_heartbeat(self, level: bool) -> None:
        if self.heartbeat and not level:
            self.heartbeat_edges += 1
        self.heartbeat = level

    def set_fan(self, on: bool) -> None:
        self.fan = on

    def set_heater(self, duty_pct: float) -> None:
        self.heater = duty_pct

    def set_servo_us(self, pulse_us: int | None) -> None:
        self.servo_us = pulse_us

    def fan_rpm(self) -> float:
        return self.rpm

    def cpu_temp(self) -> float:
        return cpu_temp_c() if math.isnan(self.cpu) else self.cpu

    def close(self) -> None:
        self.fan, self.heater, self.servo_us, self.heartbeat = False, 0.0, None, False
        self.closed = True
