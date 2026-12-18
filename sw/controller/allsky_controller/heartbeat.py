"""Watchdog heartbeat on BCM17.

The board's HC123 needs real edges within about 1.95 s or it drops PERMIT (all actuator power off). This thread
toggles the line only while the policy loop proves it is alive by calling tick(). If the loop hangs or dies, the
edges stop and the hardware cuts power. MQTT traffic never calls tick().
"""

from __future__ import annotations

import logging
import threading
import time

log = logging.getLogger(__name__)


class Heartbeat:
    def __init__(self, set_level, hz: float, alive_timeout_s: float, clock=time.monotonic):
        self._set, self._half = set_level, 0.5 / hz
        self._timeout, self._clock = alive_timeout_s, clock
        self._last_tick: float | None = None
        self._level = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.running = False  # True while edges are being produced

    def tick(self) -> None:
        self._last_tick = self._clock()

    def step(self) -> None:
        """One half-period: toggle when alive, otherwise hold the line low (no edges)."""
        alive = self._last_tick is not None and self._clock() - self._last_tick < self._timeout
        if alive:
            self._level = not self._level
            self._set(self._level)
        elif self._level:
            self._level = False
            self._set(False)
        if alive != self.running:
            log.warning("heartbeat %s", "running" if alive else "STOPPED (policy loop not alive)")
            self.running = alive

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="heartbeat", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.wait(self._half):
            try:
                self.step()
            except Exception:  # noqa: BLE001 - a GPIO error must not kill the thread silently
                log.exception("heartbeat step failed")

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        self._last_tick = None
        self._level = False
        self._set(False)
