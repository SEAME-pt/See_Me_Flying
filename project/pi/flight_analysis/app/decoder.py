"""Decode raw INAV Blackbox logs (.TXT / .BBL / .BFL) into CSVs with blackbox_decode.

The decoder is INAV's blackbox-tools (github.com/iNavFlight/blackbox-tools). install.sh builds it
into tools/blackbox-tools/obj/blackbox_decode. Override the location with BBX_DECODER=/path/to/blackbox_decode.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

RAW_EXTS = (".txt", ".bbl", ".bfl")
ROOT = Path(__file__).resolve().parent.parent
TIMEOUT_S = 300


class DecodeError(ValueError):
    pass


def find_decoder() -> str | None:
    candidates = [os.environ.get("BBX_DECODER"),
                  str(ROOT / "tools" / "blackbox-tools" / "obj" / "blackbox_decode"),
                  shutil.which("blackbox_decode")]
    for c in candidates:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    return None


def is_raw(name: str) -> bool:
    return name.lower().endswith(RAW_EXTS)


def check_raw(path: Path) -> None:
    """Reject files that are not Blackbox logs, or that were mangled by a text conversion."""
    head = path.read_bytes()[:4096]
    if b"H Product:Blackbox" not in head and b"H Product:" not in head:
        raise DecodeError("Not a raw Blackbox log (no 'H Product:' header). Upload the file copied off the "
                          "flight controller (MSC mode), or a decoded .csv.")
    data = path.read_bytes()
    bad = data.count(b"\xef\xbf\xbd")
    if bad > 1000:
        raise DecodeError(f"This file is corrupted: {bad:,} bytes were replaced by '�', which happens when a "
                          "binary log is saved or copied as text. Copy it again straight off the flight controller (MSC mode).")


def decode(raw: Path, work: Path, name: str | None = None) -> tuple[list[Path], str]:
    """Run blackbox_decode on `raw` (saved as `name`) inside `work`. Returns (csv files in flight order, decoder output)."""
    exe = find_decoder()
    if not exe:
        raise DecodeError("The Blackbox decoder is not installed on the Pi yet. Run ./install.sh again "
                          "(it builds it), or upload decoded .csv files for now.")
    check_raw(raw)
    work.mkdir(parents=True, exist_ok=True)
    safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in (name or raw.name))
    src = work / safe
    if src != raw:
        shutil.copy(raw, src)
    try:
        p = subprocess.run([exe, src.name], cwd=work, capture_output=True, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise DecodeError(f"Decoding took longer than {TIMEOUT_S} s and was stopped.")
    out = (p.stdout + "\n" + p.stderr).strip()
    stem = src.stem
    csvs = sorted(work.glob(f"{stem}.*.csv")) or sorted(work.glob(f"{stem}*.csv"))
    # keep only the main flight CSVs (blackbox_decode can also write .gps.csv / .event files)
    csvs = [c for c in csvs if not c.name.endswith((".gps.csv", ".event.csv"))]
    if not csvs:
        raise DecodeError("The decoder found no flights in this file." + (f" Decoder said: {out[-400:]}" if out else ""))
    return csvs, out
