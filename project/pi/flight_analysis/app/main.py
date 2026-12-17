"""Blackbox dashboard: upload decoded INAV Blackbox CSVs, browse them, compare tests.

Run:  uvicorn app.main:app --host 0.0.0.0 --port 8080
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import bags as bagmod
from . import health as healthmod
from . import configs as cfgmod
from . import db
from .decoder import DecodeError, decode, find_decoder, is_raw
from .ingest import ANALYSIS_VERSION, NotABlackboxCSV, analyse, flight_time_from_name, parse_iso

STATIC = Path(__file__).resolve().parent / "static"
MAX_UPLOAD_MB = 200
MAX_BAG_MB = 4096
RAW_KEEP = True   # keep the original .TXT/.BBL next to the decoded CSVs

app = FastAPI(title="Blackbox dashboard")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def _revalidate_static(request: Request, call_next):
    """Make browsers check for a newer copy of scripts/styles on every load (cheap 304 if unchanged),
    so dashboard updates show up without a hard refresh."""
    resp = await call_next(request)
    if request.url.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp

# ---------------------------------------------------------------- live updates
_subscribers: set[asyncio.Queue] = set()


async def broadcast(event: str, data: dict) -> None:
    msg = f"event: {event}\ndata: {json.dumps(data)}\n\n"
    for q in list(_subscribers):
        q.put_nowait(msg)


@app.get("/api/stream")
async def stream(request: Request):
    q: asyncio.Queue = asyncio.Queue()
    _subscribers.add(q)

    async def gen():
        try:
            yield "event: hello\ndata: {}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    yield await asyncio.wait_for(q.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            _subscribers.discard(q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ---------------------------------------------------------------- pages
@app.on_event("startup")
def _startup() -> None:
    db.init()
    import threading
    threading.Thread(target=_reanalyse_stale, daemon=True).start()


def _reanalyse_stale() -> None:
    """Re-run the analysis on logs stored by an older version (e.g. after the classifier changes).
    Types someone set by hand are kept."""
    todo = db.stale_analyses(ANALYSIS_VERSION)
    for log_id, path in todo:
        try:
            result = analyse(path)
        except Exception as e:   # keep going; a bad file shouldn't stop the rest
            print(f"re-analysis of {log_id} failed: {e}", flush=True)
            continue
        (db.CACHE_DIR / f"{log_id}.json").write_text(json.dumps(
            {"series": result["series"], "events": result["events"], "columns": result["columns"]}))
        db.set_analysis(log_id, result["metrics"], result["rows"])
    if todo:
        print(f"re-analysed {len(todo)} log(s) with classifier v{ANALYSIS_VERSION}", flush=True)


def _page(name: str) -> FileResponse:
    return FileResponse(STATIC / name, headers={"Cache-Control": "no-cache"})


@app.get("/")
def page_overview():
    return _page("index.html")


@app.get("/logs")
def page_logs():
    return _page("logs.html")


@app.get("/log/{log_id}")
def page_log(log_id: str):
    return _page("log.html")


@app.get("/latest")
def page_latest():
    return _page("log.html")


@app.get("/upload")
def page_upload():
    return _page("upload.html")


@app.get("/bags")
def page_bags():
    return _page("bags.html")


@app.get("/bag/{bag_id}")
def page_bag(bag_id: str):
    return _page("bag.html")


@app.get("/config")
def page_config():
    return _page("config.html")


# ---------------------------------------------------------------- API
@app.get("/api/logs")
def api_logs():
    return db.list_logs()


def _must(log_id: str) -> dict:
    rec = db.get(log_id)
    if not rec:
        raise HTTPException(404, "No such log" if log_id != "latest" else "No logs uploaded yet")
    return rec


@app.get("/api/logs/{log_id}")
def api_log(log_id: str):
    rec = _must(log_id)
    cache = db.CACHE_DIR / f"{rec['id']}.json"
    extra = json.loads(cache.read_text()) if cache.exists() else {}
    rec["events"] = extra.get("events", [])
    rec["columns"] = extra.get("columns", [])
    return rec


@app.get("/api/logs/{log_id}/series")
def api_series(log_id: str):
    rec = _must(log_id)
    cache = db.CACHE_DIR / f"{rec['id']}.json"
    if not cache.exists():
        raise HTTPException(404, "Series not available")
    return json.loads(cache.read_text())["series"]


@app.get("/api/logs/{log_id}/raw")
def api_raw(log_id: str, offset: int = 0, limit: int = 100, cols: str = ""):
    rec = _must(log_id)
    path = db.get_path(rec["id"])
    limit = max(1, min(limit, 1000))
    offset = max(0, offset)
    wanted = [c for c in cols.split(",") if c] or None
    df = pd.read_csv(path, skiprows=range(1, offset + 1), nrows=limit, skipinitialspace=True,
                     low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    if wanted:
        df = df[[c for c in wanted if c in df.columns]]
    return {"offset": offset, "limit": limit, "total": rec["rows"], "columns": list(df.columns),
            "rows": json.loads(df.to_json(orient="values"))}


HEALTH_VERSION = 2   # bump to recompute cached health checks after changing app/health.py


@app.get("/api/logs/{log_id}/health")
def api_log_health(log_id: str):
    rec = _must(log_id)
    cache = db.CACHE_DIR / f"health_{rec['id']}.json"
    if cache.exists():
        data = json.loads(cache.read_text())
        if data.get("_v") == HEALTH_VERSION:
            return data
    data = healthmod.check(db.get_path(rec["id"]))
    data["_v"] = HEALTH_VERSION
    cache.write_text(json.dumps(data))
    return data


@app.get("/api/status")
def api_status():
    exe = find_decoder()
    return {"decoder": bool(exe), "decoder_path": exe or ""}


@app.get("/api/logs/{log_id}/download-raw")
def api_download_raw(log_id: str):
    rec = _must(log_id)
    p = db.get_raw_path(rec["id"])
    if not p or not Path(p).exists():
        raise HTTPException(404, "No raw log stored for this entry")
    return FileResponse(p, filename=rec.get("raw_name") or Path(p).name, media_type="application/octet-stream")


@app.get("/api/logs/{log_id}/download")
def api_download(log_id: str):
    rec = _must(log_id)
    return FileResponse(db.get_path(rec["id"]), filename=rec["filename"], media_type="text/csv")


@app.patch("/api/logs/{log_id}")
async def api_update(log_id: str, request: Request):
    _must(log_id)
    body = await request.json()
    if "flight_time" in body:
        body["flight_time"] = parse_iso(body["flight_time"])
    db.update(log_id, body)
    rec = db.get(log_id)
    await broadcast("log_updated", {"id": log_id})
    return rec


@app.delete("/api/logs/{log_id}")
async def api_delete(log_id: str):
    rec = _must(log_id)
    path = db.get_path(rec["id"])
    raw = db.get_raw_path(rec["id"])
    db.delete(rec["id"])
    for p in (Path(path), db.CACHE_DIR / f"{rec['id']}.json", db.CACHE_DIR / f"health_{rec['id']}.json",
              *db.CACHE_DIR.glob(f"col_{rec['id']}_*.json")):
        p.unlink(missing_ok=True)
    for bg in db.list_bags(rec["id"]):
        db.update_bag(bg["id"], {"log_id": ""})
    if raw and not db.raw_in_use(raw):
        Path(raw).unlink(missing_ok=True)
    await broadcast("log_deleted", {"id": rec["id"]})
    return {"deleted": rec["id"]}


SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def _ingest_file(tmp: Path, filename: str, notes: str, tags: str, who: str, when: str | None,
                 file_time: str | None = None, raw_name: str = "", raw_path: str = "") -> dict:
    sha = hashlib.sha256(tmp.read_bytes()).hexdigest()
    dup = db.find_sha(sha)
    if dup:
        tmp.unlink(missing_ok=True)
        # an earlier upload had no date: fill it in from this upload's file time
        new_ft = parse_iso(when) or parse_iso(file_time)
        if not dup["flight_time"] and new_ft:
            db.update(dup["id"], {"flight_time": new_ft})
            return {"status": "date_fixed", "id": dup["id"], "filename": filename, "flight_time": new_ft}
        return {"status": "duplicate", "id": dup["id"], "filename": filename}
    try:
        result = analyse(str(tmp))
    except NotABlackboxCSV as e:
        tmp.unlink(missing_ok=True)
        return {"status": "rejected", "filename": filename, "error": str(e)}
    ft, seq = flight_time_from_name(filename)
    # priority: date typed in the form > date in the file name > the file's own timestamp
    ft = parse_iso(when) or ft or parse_iso(file_time)
    log_id = uuid.uuid4().hex[:10]
    day = (ft or datetime.now().isoformat())[:10]
    dest_dir = db.LOG_DIR / day
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{log_id}_{SAFE.sub('_', filename)}"
    shutil.move(str(tmp), dest)
    (db.CACHE_DIR / f"{log_id}.json").write_text(json.dumps(
        {"series": result["series"], "events": result["events"], "columns": result["columns"]}))
    db.insert({
        "id": log_id, "filename": filename, "path": str(dest), "sha256": sha,
        "size_bytes": dest.stat().st_size, "flight_time": ft, "seq": seq,
        "uploaded_at": datetime.now().isoformat(timespec="seconds"), "uploaded_by": who,
        "kind": result["metrics"].get("kind", ""), "notes": notes, "tags": tags,
        "rows": result["rows"], "metrics": result["metrics"],
        "raw_name": raw_name, "raw_path": raw_path,
    })
    return {"status": "added", "id": log_id, "filename": filename}


def _ingest_raw(tmp: Path, name: str, notes: str, tags: str, who: str, when: str | None,
                file_time: str | None) -> list[dict]:
    """Decode a raw .TXT/.BBL and ingest every flight in it. One result per flight."""
    work = db.DATA_DIR / f".decode_{uuid.uuid4().hex}"
    try:
        try:
            csvs, _ = decode(tmp, work / "in", name)
        except DecodeError as e:
            return [{"status": "rejected", "filename": name, "error": str(e)}]
        raw_path = ""
        if RAW_KEEP:
            ft, _ = flight_time_from_name(name)
            day = (parse_iso(when) or ft or parse_iso(file_time) or datetime.now().isoformat())[:10]
            dest = db.RAW_DIR / day / f"{uuid.uuid4().hex[:8]}_{SAFE.sub('_', name)}"
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(tmp, dest)
            raw_path = str(dest)
        out = []
        for c in csvs:
            # blackbox_decode names flights <stem>.01.csv, <stem>.02.csv, ...
            csv_tmp = db.DATA_DIR / f".upload_{uuid.uuid4().hex}"
            shutil.move(str(c), csv_tmp)
            r = _ingest_file(csv_tmp, c.name, notes, tags, who, when, file_time, name, raw_path)
            r["from_raw"] = name
            out.append(r)
        if raw_path and not any(r["status"] == "added" for r in out):
            Path(raw_path).unlink(missing_ok=True)       # nothing new came from it: don't keep a copy
        return out
    finally:
        tmp.unlink(missing_ok=True)
        shutil.rmtree(work, ignore_errors=True)


@app.post("/api/upload")
async def api_upload(files: list[UploadFile] = File(...), notes: str = Form(""), tags: str = Form(""),
                     uploaded_by: str = Form(""), flight_time: str = Form(""), file_times: str = Form("")):
    out = []
    try:
        times = json.loads(file_times) if file_times else []
    except ValueError:
        times = []
    for i, f in enumerate(files):
        ftime = times[i] if i < len(times) and isinstance(times[i], str) else None
        name = Path(f.filename or "upload.csv").name
        raw = is_raw(name)
        bag = name.lower().endswith(".mcap")
        if not raw and not bag and not name.lower().endswith(".csv"):
            out.append({"status": "rejected", "filename": name,
                        "error": "Upload a Blackbox log (.TXT / .BBL / .csv) or a ROS 2 bag (.mcap)."})
            continue
        limit_mb = MAX_BAG_MB if bag else MAX_UPLOAD_MB
        tmp = db.DATA_DIR / f".upload_{uuid.uuid4().hex}"
        size = 0
        with tmp.open("wb") as fh:
            while chunk := await f.read(1 << 20):
                size += len(chunk)
                if size > limit_mb << 20:
                    break
                fh.write(chunk)
        if size > limit_mb << 20:
            tmp.unlink(missing_ok=True)
            out.append({"status": "rejected", "filename": name, "error": f"Larger than {limit_mb} MB."})
            continue
        if bag:
            res = await run_in_threadpool(_ingest_bag, tmp, name, notes, tags, uploaded_by)
            out.append(res)
            if res["status"] == "added":
                await broadcast("bag_added", {"id": res["id"], "filename": name})
            continue
        if raw:
            results = await run_in_threadpool(_ingest_raw, tmp, name, notes, tags, uploaded_by, flight_time or None, ftime)
        else:
            results = [await run_in_threadpool(_ingest_file, tmp, name, notes, tags, uploaded_by, flight_time or None, ftime)]
        for res in results:
            out.append(res)
            if res["status"] == "added":
                rec = db.get(res["id"])
                await broadcast("log_added", {"id": res["id"], "filename": res["filename"],
                                              "flight_time": rec["flight_time"], "kind": rec["kind"]})
            elif res["status"] == "date_fixed":
                await broadcast("log_updated", {"id": res["id"]})
    return out


def ingest_path(path: str, notes: str = "", tags: str = "", who: str = "import") -> dict:
    """Used by scripts/import_folder.py (copies the file, keeps the original)."""
    db.init()
    tmp = db.DATA_DIR / f".upload_{uuid.uuid4().hex}"
    shutil.copy(path, tmp)
    mtime = datetime.fromtimestamp(Path(path).stat().st_mtime).isoformat(timespec="seconds")
    return _ingest_file(tmp, Path(path).name, notes, tags, who, None, mtime)


# ---------------------------------------------------------------- diff all snapshots
def _cfg_must(cfg_id: str) -> dict:
    c = db.get_config(cfg_id)
    if not c:
        raise HTTPException(404, "No such config")
    return c


@app.get("/api/configs")
def api_configs():
    items = db.list_configs()
    prev = None
    for it in items:                         # number of settings changed vs the one before
        full = db.get_config(it["id"])
        cur = cfgmod.parse(full["text"])
        it["settings"] = len(cur)
        it["changes"] = len(cfgmod.compare(prev, cur)) if prev is not None else None
        prev = cur
    return items


@app.get("/api/configs/at")
def api_config_at(t: str):
    return db.config_at(t) or {}


@app.get("/api/configs/{cfg_id}")
def api_config(cfg_id: str, against: str = ""):
    c = _cfg_must(cfg_id)
    base = _cfg_must(against) if against else db.previous_config(c)
    cur = cfgmod.parse(c["text"])
    c["info"] = cfgmod.info(c["text"])
    c["settings"] = len(cur)
    c["against"] = {k: base[k] for k in ("id", "taken_at", "uploaded_by", "note")} if base else None
    c["diff"] = cfgmod.compare(cfgmod.parse(base["text"]), cur) if base else []
    return c


@app.get("/api/configs/{cfg_id}/download")
def api_config_download(cfg_id: str):
    c = _cfg_must(cfg_id)
    name = f"diff_all_{c['taken_at'][:16].replace(':', '').replace('T', '_')}.txt"
    return PlainTextResponse(c["text"], headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.post("/api/configs")
async def api_config_upload(text: str = Form(""), file: UploadFile | None = File(None), uploaded_by: str = Form(""),
                            note: str = Form(""), taken_at: str = Form("")):
    if file is not None and file.filename:
        raw = await file.read()
        if len(raw) > 2 * 1024 * 1024:
            raise HTTPException(413, "That file is too big for a diff all (2 MB max).")
        text = raw.decode("utf-8", errors="replace")
    text = cfgmod.clean(text or "")
    try:
        cfgmod.parse(text)
    except cfgmod.NotADiff as e:
        raise HTTPException(400, str(e))
    sha = hashlib.sha256(text.encode()).hexdigest()
    latest = db.get_config("latest")
    if latest and latest["sha256"] == sha:
        return {"status": "unchanged", "id": latest["id"]}
    now = datetime.now().isoformat(timespec="seconds")
    inf = cfgmod.info(text)
    rec = {"id": uuid.uuid4().hex[:10], "uploaded_at": now, "taken_at": parse_iso(taken_at) or now,
           "uploaded_by": uploaded_by.strip(), "note": note.strip(), "firmware": inf["firmware"],
           "board": inf["board"] or inf["target"], "sha256": sha, "text": text}
    db.insert_config(rec)
    await broadcast("config_added", {"id": rec["id"]})
    return {"status": "added", "id": rec["id"]}


@app.patch("/api/configs/{cfg_id}")
async def api_config_update(cfg_id: str, request: Request):
    _cfg_must(cfg_id)
    body = await request.json()
    if "taken_at" in body:
        body["taken_at"] = parse_iso(body["taken_at"]) or None
        if not body["taken_at"]:
            body.pop("taken_at")
    db.update_config(cfg_id, body)
    await broadcast("config_updated", {"id": cfg_id})
    return db.get_config(cfg_id) and {"ok": True}


@app.delete("/api/configs/{cfg_id}")
async def api_config_delete(cfg_id: str):
    _cfg_must(cfg_id)
    db.delete_config(cfg_id)
    await broadcast("config_deleted", {"id": cfg_id})
    return {"ok": True}


# ---------------------------------------------------------------- ROS bags
def _bag_must(bag_id: str) -> dict:
    b = db.get_bag(bag_id)
    if not b:
        raise HTTPException(404, "No such bag")
    return b


def _ingest_bag(tmp: Path, name: str, notes: str, tags: str, who: str) -> dict:
    try:
        sha = hashlib.sha256()
        with tmp.open("rb") as fh:
            while chunk := fh.read(1 << 20):
                sha.update(chunk)
        sha = sha.hexdigest()
        dup = db.find_bag_sha(sha)
        if dup:
            return {"status": "duplicate", "id": dup["id"], "filename": name, "kind": "bag"}
        # rosbags wants the .mcap extension
        probe = tmp.with_suffix(".mcap")
        tmp.rename(probe)
        tmp = probe
        try:
            ix = bagmod.index(tmp)
        except bagmod.NotABag as e:
            return {"status": "rejected", "filename": name, "error": str(e)}
        bag_id = uuid.uuid4().hex[:10]
        dest = db.BAG_DIR / ix["start_time"][:10] / f"{bag_id}_{SAFE.sub('_', name)}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(tmp), dest)
        log = db.nearest_log(ix["start_time"])
        offset = 0.0
        if log:
            offset = round((datetime.fromisoformat(log["flight_time"]) -
                            datetime.fromisoformat(ix["start_time"])).total_seconds(), 2)
        db.insert_bag({"id": bag_id, "filename": name, "path": str(dest), "sha256": sha,
                       "size_bytes": dest.stat().st_size, "start_time": ix["start_time"],
                       "duration_s": ix["duration_s"], "messages": ix["messages"],
                       "uploaded_at": datetime.now().isoformat(timespec="seconds"), "uploaded_by": who.strip(),
                       "notes": notes.strip(), "tags": tags.strip(), "topics": ix["topics"],
                       "log_id": log["id"] if log else "", "offset_s": offset})
        return {"status": "added", "id": bag_id, "filename": name, "kind": "bag",
                "linked_log": log["filename"] if log else None}
    finally:
        tmp.unlink(missing_ok=True)


@app.get("/api/bags")
def api_bags(log: str = ""):
    return db.list_bags(log)


@app.get("/api/bags/{bag_id}")
def api_bag(bag_id: str):
    b = _bag_must(bag_id)
    b["log"] = db.get(b["log_id"]) if b["log_id"] else None
    return b


@app.get("/api/bags/{bag_id}/topic")
def api_bag_topic(bag_id: str, name: str):
    b = _bag_must(bag_id)
    if name not in {t["topic"] for t in b["topics"]}:
        raise HTTPException(404, "No such topic in this bag")
    cache = db.CACHE_DIR / f"bag_{b['id']}_{hashlib.sha1(name.encode()).hexdigest()[:12]}.json"
    return bagmod.topic_series(Path(db.get_bag_path(b["id"])), name, cache)


@app.get("/api/bags/{bag_id}/download")
def api_bag_download(bag_id: str):
    b = _bag_must(bag_id)
    return FileResponse(db.get_bag_path(b["id"]), filename=b["filename"], media_type="application/octet-stream")


@app.get("/api/bags/{bag_id}/align")
def api_bag_align(bag_id: str, log: str, col: str, topic: str, field: str, scale: float = 1.0, search: float = 600):
    b = _bag_must(bag_id)
    bb = api_log_column(log, col)
    ts = api_bag_topic(bag_id, topic)
    if field not in ts:
        raise HTTPException(404, "No such field")
    guess = b["offset_s"] if b["log_id"] == log else 0.0
    try:
        off, score = bagmod.best_offset(np.array(bb["t"], float), np.array([np.nan if v is None else v for v in bb["v"]], float),
                                        np.array(ts["t"], float),
                                        np.array([np.nan if v is None else v * scale for v in ts[field]], float),
                                        guess=guess, search=search)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"offset_s": off, "score": score}


@app.patch("/api/bags/{bag_id}")
async def api_bag_update(bag_id: str, request: Request):
    _bag_must(bag_id)
    body = await request.json()
    if "offset_s" in body:
        body["offset_s"] = float(body["offset_s"] or 0)
    db.update_bag(bag_id, body)
    await broadcast("bag_updated", {"id": bag_id})
    return {"ok": True}


@app.delete("/api/bags/{bag_id}")
async def api_bag_delete(bag_id: str):
    b = _bag_must(bag_id)
    path = db.get_bag_path(b["id"])
    db.delete_bag(b["id"])
    Path(path).unlink(missing_ok=True)
    for c in db.CACHE_DIR.glob(f"bag_{b['id']}_*.json"):
        c.unlink(missing_ok=True)
    await broadcast("bag_deleted", {"id": b["id"]})
    return {"ok": True}


# ---------------------------------------------------------------- one Blackbox column (for overlays)
@app.get("/api/logs/{log_id}/column")
def api_log_column(log_id: str, name: str):
    rec = _must(log_id)
    cache = db.CACHE_DIR / f"col_{rec['id']}_{hashlib.sha1(name.encode()).hexdigest()[:12]}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    path = db.get_path(rec["id"])
    header = {c.strip(): c for c in pd.read_csv(path, nrows=0).columns}
    if name not in header:
        raise HTTPException(404, "No such column")
    df = pd.read_csv(path, usecols=[header["time (us)"], header[name]])
    t = (df.iloc[:, 0] - df.iloc[0, 0]).to_numpy(float) / 1e6
    out = bagmod._downsample(t, {"v": pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(float)})
    cache.write_text(json.dumps(out))
    return out
