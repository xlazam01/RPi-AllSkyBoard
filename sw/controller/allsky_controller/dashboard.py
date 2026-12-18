"""Data files for the web dashboard: state.json (every publish) and history.json (one point per period, N hours).

Both are written atomically next to the page (default /var/www/html/allsky/dashboard/), so Apache serves them
as static files. History survives restarts: it is reloaded from history.json and trimmed.
"""

from __future__ import annotations

import json
import logging
import math
import os
import sqlite3
import tempfile
import time
from collections import deque
from pathlib import Path

log = logging.getLogger(__name__)

# Short keys keep history.json small (48 h at 1 min = 2880 points).
HISTORY_FIELDS = ("dt", "drh", "dd", "at", "arh", "ad", "lux", "sqm", "dm", "rpm", "cpu", "heat", "ir", "ird", "lc")


def _num(x, nd=2):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), nd)


def history_point(t: float, state: dict) -> dict:
    s = state["sensors"]
    return {
        "t": int(t),
        "dt": _num(s.get("dome_temp")), "drh": _num(s.get("dome_rh"), 1), "dd": _num(s.get("dome_dew")),
        "at": _num(s.get("air_temp")), "arh": _num(s.get("air_rh"), 1), "ad": _num(s.get("air_dew")),
        "lux": _num(s.get("sky_lux"), 4), "sqm": _num(state.get("sky_sqm")), "dm": _num(state.get("dew_margin")),
        "rpm": _num(state.get("fan_rpm"), 0), "cpu": _num(state.get("cpu_temp_c"), 1),
        "heat": _num(state["outputs"].get("heater_duty"), 0),
        "ir": _num(s.get("ir_sky")), "ird": _num(state.get("ir_delta")), "lc": _num(s.get("lightning_count"), 0),
    }


def write_atomic(path: Path, data) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"))
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class Dashboard:
    def __init__(self, cfg: dict, wall=time.time):
        d = cfg["dashboard"]
        self.dir = Path(d["dir"])
        self.period = d["history_period_s"]
        self.keep_s = d["history_hours"] * 3600
        self._wall = wall
        self._points: deque[dict] = deque()
        self._next = 0.0
        self._next_events = 0.0
        self.events_period = d["events_period_s"]
        self._next_archive = 0.0
        self.archive_period = d["archive_period_s"]
        self.indi_db, self.images_dir, self.images_url = d["indi_db"], d["indi_images_dir"], d["indi_images_url"]
        self.dir.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        try:
            pts = json.loads((self.dir / "history.json").read_text(encoding="utf-8")).get("points", [])
        except (OSError, ValueError):
            return
        cutoff = self._wall() - self.keep_s
        self._points.extend(p for p in pts if isinstance(p, dict) and p.get("t", 0) >= cutoff)
        log.info("dashboard history: %d points reloaded", len(self._points))

    def update_events(self) -> None:
        """events.json from indi-allsky's database, at most once per events_period_s. Failures are logged only."""
        now = self._wall()
        if now < self._next_events:
            return
        self._next_events = now + self.events_period
        from datetime import datetime
        from .events import read_events
        try:
            ev = read_events(self.indi_db, self.images_dir, self.images_url, datetime.fromtimestamp(now))
        except (OSError, sqlite3.Error) as e:
            log.warning("events: %s", e)
            return
        write_atomic(self.dir / "events.json", dict(ev, unix=int(now)))

    def update_archive(self) -> None:
        """archive.json (timelapses, keograms, star trails per session), at most once per archive_period_s."""
        now = self._wall()
        if now < self._next_archive:
            return
        self._next_archive = now + self.archive_period
        from .archive import read_archive
        try:
            ar = read_archive(self.indi_db, self.images_dir, self.images_url)
        except (OSError, sqlite3.Error) as e:
            log.warning("archive: %s", e)
            return
        write_atomic(self.dir / "archive.json", dict(ar, unix=int(now)))

    def update(self, state: dict) -> None:
        now = self._wall()
        state = dict(state, unix=int(now))
        write_atomic(self.dir / "state.json", state)
        self.update_events()
        self.update_archive()
        if now >= self._next:
            self._next = now + self.period
            self._points.append(history_point(now, state))
            while self._points and self._points[0]["t"] < now - self.keep_s:
                self._points.popleft()
            write_atomic(self.dir / "history.json",
                         {"period_s": self.period, "fields": HISTORY_FIELDS, "points": list(self._points)})
