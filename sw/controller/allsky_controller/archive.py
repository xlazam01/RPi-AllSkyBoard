"""Night archive for the dashboard: timelapses, keograms and star trails per session, from indi-allsky's database.

Read-only. A session is one indi-allsky dayDate + night flag ("2026-11-24 night" = the night of the 24th to the
25th). Files that indi-allsky has already expired from disk are left out.
"""

from __future__ import annotations

import os
import sqlite3

from .events import _url

# table -> key in the session dict; all share filename, dayDate, night, success, thumbnail_uuid
_TABLES = {"video": "timelapse", "keogram": "keogram", "startrail": "startrail", "startrailvideo": "startrail_video"}


def _tables(con) -> set[str]:
    return {r[0] for r in con.execute("select name from sqlite_master where type='table'")}


def read_archive(db_path: str, images_dir: str, images_url: str, limit: int = 120) -> dict:
    """Sessions newest first, at most `limit` (dayDate, night) pairs."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2)
    try:
        con.row_factory = sqlite3.Row
        have = _tables(con)
        thumbs = {}
        if "thumbnail" in have:
            thumbs = {r["uuid"]: r["filename"] for r in con.execute(
                "select uuid, filename from thumbnail where uuid is not null")}
        sessions: dict[tuple[str, bool], dict] = {}
        for table, key in _TABLES.items():
            if table not in have:
                continue
            rows = con.execute(f"select * from {table} where success = 1 order by createDate").fetchall()
            for r in rows:
                path = os.path.join(images_dir, r["filename"])
                if not os.path.isfile(path):
                    continue
                item = {"url": _url(images_url, r["filename"]), "size": os.path.getsize(path),
                        "created": str(r["createDate"])[:19]}
                cols = r.keys()
                tf = thumbs.get(r["thumbnail_uuid"]) if "thumbnail_uuid" in cols else None
                if tf and os.path.isfile(os.path.join(images_dir, tf)):
                    item["thumb"] = _url(images_url, tf)
                if "frames" in cols:
                    item["frames"] = r["frames"]
                if "framerate" in cols and r["framerate"]:
                    item["duration_s"] = round(r["frames"] / r["framerate"], 1)
                s = sessions.setdefault((str(r["dayDate"]), bool(r["night"])),
                                        {"date": str(r["dayDate"]), "night": bool(r["night"])})
                s[key] = item  # rows ordered by createDate: the newest one of a session wins
    finally:
        con.close()
    out = sorted(sessions.values(), key=lambda s: (s["date"], s["night"]), reverse=True)
    return {"sessions": out[:limit]}
