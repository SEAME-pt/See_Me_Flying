"""Tiny SQLite store for log metadata. Series/metrics caches live as JSON files."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from pathlib import Path

DATA_DIR = Path(os.environ.get("BBX_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
LOG_DIR = DATA_DIR / "logs"
CACHE_DIR = DATA_DIR / "cache"
BAG_DIR = DATA_DIR / "bags"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "dashboard.sqlite"

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS logs (
    id           TEXT PRIMARY KEY,
    filename     TEXT NOT NULL,
    path         TEXT NOT NULL,
    sha256       TEXT UNIQUE NOT NULL,
    size_bytes   INTEGER,
    flight_time  TEXT,            -- ISO, from file name or the upload form
    seq          INTEGER DEFAULT 0, -- .01 / .02 ... within one Blackbox session
    uploaded_at  TEXT NOT NULL,
    uploaded_by  TEXT DEFAULT '',
    kind         TEXT DEFAULT '',  -- flight / hand / bench / short (editable)
    notes        TEXT DEFAULT '',
    tags         TEXT DEFAULT '',
    rows         INTEGER,
    metrics      TEXT,             -- JSON
    raw_name     TEXT DEFAULT '', -- original .TXT/.BBL this CSV was decoded from
    raw_path     TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS bags (
    id           TEXT PRIMARY KEY,
    filename     TEXT NOT NULL,
    path         TEXT NOT NULL,
    sha256       TEXT UNIQUE NOT NULL,
    size_bytes   INTEGER,
    start_time   TEXT,             -- ISO, local time of the first message
    duration_s   REAL,
    messages     INTEGER,
    uploaded_at  TEXT NOT NULL,
    uploaded_by  TEXT DEFAULT '',
    notes        TEXT DEFAULT '',
    tags         TEXT DEFAULT '',
    topics       TEXT,             -- JSON
    log_id       TEXT DEFAULT '',  -- linked Blackbox log
    offset_s     REAL DEFAULT 0    -- bag time = Blackbox time + offset_s
);
CREATE TABLE IF NOT EXISTS configs (
    id           TEXT PRIMARY KEY,
    uploaded_at  TEXT NOT NULL,
    taken_at     TEXT NOT NULL,     -- when this config was on the drone (defaults to upload time)
    uploaded_by  TEXT DEFAULT '',
    note         TEXT DEFAULT '',
    firmware     TEXT DEFAULT '',
    board        TEXT DEFAULT '',
    sha256       TEXT NOT NULL,
    text         TEXT NOT NULL
);
"""


def init() -> None:
    for d in (DATA_DIR, LOG_DIR, CACHE_DIR, RAW_DIR, BAG_DIR):
        d.mkdir(parents=True, exist_ok=True)
    with _conn() as c:
        c.executescript(SCHEMA)
        cols = {r["name"] for r in c.execute("PRAGMA table_info(logs)")}
        for col in ("raw_name", "raw_path"):          # upgrade databases made by the first version
            if col not in cols:
                c.execute(f"ALTER TABLE logs ADD COLUMN {col} TEXT DEFAULT ''")
        if "kind_manual" not in cols:                   # 1 = someone set the type by hand; re-analysis keeps it
            c.execute("ALTER TABLE logs ADD COLUMN kind_manual INTEGER DEFAULT 0")


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def _row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["metrics"] = json.loads(d["metrics"] or "{}")
    d.pop("path", None)
    d["has_raw"] = bool(d.pop("raw_path", ""))
    return d


ORDER = "ORDER BY COALESCE(flight_time, uploaded_at) ASC, seq ASC, uploaded_at ASC"


def list_logs() -> list[dict]:
    with _conn() as c:
        return [_row(r) for r in c.execute(f"SELECT * FROM logs {ORDER}")]


def get(log_id: str) -> dict | None:
    with _conn() as c:
        if log_id == "latest":
            r = c.execute("SELECT * FROM logs ORDER BY rowid DESC LIMIT 1").fetchone()
        else:
            r = c.execute("SELECT * FROM logs WHERE id = ?", (log_id,)).fetchone()
    return _row(r) if r else None


def get_path(log_id: str) -> str | None:
    with _conn() as c:
        r = c.execute("SELECT path FROM logs WHERE id = ?", (log_id,)).fetchone()
    return r["path"] if r else None


def get_raw_path(log_id: str) -> str | None:
    with _conn() as c:
        r = c.execute("SELECT raw_path FROM logs WHERE id = ?", (log_id,)).fetchone()
    return r["raw_path"] if r and r["raw_path"] else None


def raw_in_use(raw_path: str) -> int:
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM logs WHERE raw_path = ?", (raw_path,)).fetchone()[0]


def find_sha(sha: str) -> dict | None:
    with _conn() as c:
        r = c.execute("SELECT * FROM logs WHERE sha256 = ?", (sha,)).fetchone()
    return _row(r) if r else None


def insert(rec: dict) -> None:
    rec = dict(rec)
    rec["metrics"] = json.dumps(rec.get("metrics", {}))
    cols = ",".join(rec)
    qs = ",".join("?" for _ in rec)
    with _lock, _conn() as c:
        c.execute(f"INSERT INTO logs ({cols}) VALUES ({qs})", tuple(rec.values()))


def update(log_id: str, fields: dict) -> None:
    allowed = {k: v for k, v in fields.items() if k in ("notes", "tags", "kind", "flight_time", "uploaded_by")}
    if not allowed:
        return
    if "kind" in allowed:
        allowed["kind_manual"] = 1
    sets = ",".join(f"{k} = ?" for k in allowed)
    with _lock, _conn() as c:
        c.execute(f"UPDATE logs SET {sets} WHERE id = ?", (*allowed.values(), log_id))


def stale_analyses(version: int) -> list[tuple[str, str]]:
    """(id, path) of logs analysed with an older classifier."""
    with _conn() as c:
        rows = c.execute("SELECT id, path, metrics FROM logs").fetchall()
    out = []
    for r in rows:
        try:
            v = json.loads(r["metrics"] or "{}").get("analysis_version", 1)
        except ValueError:
            v = 1
        if v < version:
            out.append((r["id"], r["path"]))
    return out


def set_analysis(log_id: str, metrics: dict, rows: int) -> None:
    """Store a fresh analysis; the type is only replaced if nobody set it by hand."""
    with _lock, _conn() as c:
        c.execute("UPDATE logs SET metrics = ?, rows = ?, "
                  "kind = CASE WHEN COALESCE(kind_manual, 0) = 1 THEN kind ELSE ? END WHERE id = ?",
                  (json.dumps(metrics), rows, metrics.get("kind", ""), log_id))


def delete(log_id: str) -> None:
    with _lock, _conn() as c:
        c.execute("DELETE FROM logs WHERE id = ?", (log_id,))


# ---------------------------------------------------------------- diff all snapshots
CFG_COLS = "id, uploaded_at, taken_at, uploaded_by, note, firmware, board, sha256, length(text) AS size"


def list_configs() -> list[dict]:
    with _conn() as c:
        return [dict(r) for r in c.execute(f"SELECT {CFG_COLS} FROM configs ORDER BY taken_at ASC, uploaded_at ASC")]


def get_config(cfg_id: str) -> dict | None:
    with _conn() as c:
        if cfg_id == "latest":
            r = c.execute("SELECT * FROM configs ORDER BY taken_at DESC, uploaded_at DESC LIMIT 1").fetchone()
        else:
            r = c.execute("SELECT * FROM configs WHERE id = ?", (cfg_id,)).fetchone()
    return dict(r) if r else None


def previous_config(cfg: dict) -> dict | None:
    with _conn() as c:
        r = c.execute("SELECT * FROM configs WHERE (taken_at < ?) OR (taken_at = ? AND uploaded_at < ?) "
                      "ORDER BY taken_at DESC, uploaded_at DESC LIMIT 1",
                      (cfg["taken_at"], cfg["taken_at"], cfg["uploaded_at"])).fetchone()
    return dict(r) if r else None


def config_at(iso: str) -> dict | None:
    """The config that was on the drone at time `iso` (latest snapshot taken at or before it)."""
    with _conn() as c:
        r = c.execute(f"SELECT {CFG_COLS} FROM configs WHERE taken_at <= ? ORDER BY taken_at DESC, uploaded_at DESC LIMIT 1",
                      (iso,)).fetchone()
    return dict(r) if r else None


def insert_config(rec: dict) -> None:
    with _lock, _conn() as c:
        c.execute("INSERT INTO configs (id, uploaded_at, taken_at, uploaded_by, note, firmware, board, sha256, text) "
                  "VALUES (:id, :uploaded_at, :taken_at, :uploaded_by, :note, :firmware, :board, :sha256, :text)", rec)


def update_config(cfg_id: str, fields: dict) -> None:
    allowed = {k: v for k, v in fields.items() if k in ("note", "uploaded_by", "taken_at")}
    if not allowed:
        return
    with _lock, _conn() as c:
        c.execute(f"UPDATE configs SET {', '.join(f'{k} = ?' for k in allowed)} WHERE id = ?", (*allowed.values(), cfg_id))


def delete_config(cfg_id: str) -> None:
    with _lock, _conn() as c:
        c.execute("DELETE FROM configs WHERE id = ?", (cfg_id,))


# ---------------------------------------------------------------- ROS bags
def _bag(r: sqlite3.Row, full: bool = False) -> dict:
    d = dict(r)
    d.pop("path", None)
    topics = json.loads(d.pop("topics") or "[]")
    d["topic_count"] = len(topics)
    if full:
        d["topics"] = topics
    return d


def list_bags(log_id: str = "") -> list[dict]:
    with _conn() as c:
        if log_id:
            rows = c.execute("SELECT * FROM bags WHERE log_id = ? ORDER BY start_time", (log_id,))
        else:
            rows = c.execute("SELECT * FROM bags ORDER BY COALESCE(start_time, uploaded_at) ASC")
        return [_bag(r) for r in rows]


def get_bag(bag_id: str) -> dict | None:
    with _conn() as c:
        if bag_id == "latest":
            r = c.execute("SELECT * FROM bags ORDER BY rowid DESC LIMIT 1").fetchone()
        else:
            r = c.execute("SELECT * FROM bags WHERE id = ?", (bag_id,)).fetchone()
    return _bag(r, full=True) if r else None


def get_bag_path(bag_id: str) -> str | None:
    with _conn() as c:
        r = c.execute("SELECT path FROM bags WHERE id = ?", (bag_id,)).fetchone()
    return r["path"] if r else None


def find_bag_sha(sha: str) -> dict | None:
    with _conn() as c:
        r = c.execute("SELECT * FROM bags WHERE sha256 = ?", (sha,)).fetchone()
    return _bag(r) if r else None


def insert_bag(rec: dict) -> None:
    rec = {**rec, "topics": json.dumps(rec["topics"])}
    cols = ", ".join(rec)
    with _lock, _conn() as c:
        c.execute(f"INSERT INTO bags ({cols}) VALUES ({', '.join(':' + k for k in rec)})", rec)


def update_bag(bag_id: str, fields: dict) -> None:
    allowed = {k: v for k, v in fields.items() if k in ("notes", "tags", "uploaded_by", "log_id", "offset_s")}
    if not allowed:
        return
    with _lock, _conn() as c:
        c.execute(f"UPDATE bags SET {', '.join(f'{k} = ?' for k in allowed)} WHERE id = ?", (*allowed.values(), bag_id))


def delete_bag(bag_id: str) -> None:
    with _lock, _conn() as c:
        c.execute("DELETE FROM bags WHERE id = ?", (bag_id,))


def nearest_log(iso: str, window_s: float = 900) -> dict | None:
    """The Blackbox log whose start is closest to `iso`, within `window_s`."""
    with _conn() as c:
        r = c.execute("SELECT *, ABS(julianday(flight_time) - julianday(?)) * 86400 AS gap FROM logs "
                      "WHERE flight_time IS NOT NULL ORDER BY gap ASC LIMIT 1", (iso,)).fetchone()
    if not r or r["gap"] is None or r["gap"] > window_s:
        return None
    return _row(r)
