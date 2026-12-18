"""Sky events for the dashboard, read from indi-allsky's database (read-only): keograms and meteor detections.

indi-allsky stores image paths relative to its images folder, which Apache serves at /indi-allsky/images/.
"""

from __future__ import annotations

import glob
import os
import sqlite3
from datetime import datetime, timedelta


def _url(base: str, rel: str | None) -> str | None:
    return None if not rel else f"{base.rstrip('/')}/{rel.lstrip('/')}"


def read_events(db_path: str, images_dir: str, images_url: str, now: datetime, limit: int = 12) -> dict:
    """Latest keograms, the realtime keogram, and recent frames with detections. `now` is local time."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2)
    try:
        con.row_factory = sqlite3.Row
        keos = con.execute("select filename, dayDate, night, createDate from keogram "
                           "order by createDate desc limit 4").fetchall()
        since = (now - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
        dets = con.execute("select filename, createDate, detections, sqm, stars from image "
                           "where detections > 0 and createDate >= ? order by createDate desc limit ?",
                           (since, limit)).fetchall()
        n24 = con.execute("select count(*), coalesce(sum(detections), 0) from image "
                          "where detections > 0 and createDate >= ?", (since,)).fetchone()
    finally:
        con.close()

    rt = sorted(glob.glob(os.path.join(images_dir, "ccd_*", "realtime_keogram.jpg")), key=os.path.getmtime)
    realtime = None
    if rt:
        realtime = {"url": _url(images_url, os.path.relpath(rt[-1], images_dir).replace(os.sep, "/")),
                    "mtime": int(os.path.getmtime(rt[-1]))}
    return {
        "realtime_keogram": realtime,
        "keograms": [{"url": _url(images_url, k["filename"]), "date": k["dayDate"],
                      "night": bool(k["night"]), "created": k["createDate"][:19]} for k in keos],
        "detections_24h": {"frames": n24[0], "lines": n24[1]},
        "detections": [{"url": _url(images_url, d["filename"]), "time": d["createDate"][:19],
                        "lines": d["detections"], "sqm": d["sqm"], "stars": d["stars"]} for d in dets],
    }
