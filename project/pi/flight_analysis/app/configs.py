"""INAV `diff all` snapshots: parse into settings and compare two versions."""
from __future__ import annotations

import re

# commands that switch which profile the following `set` lines belong to
SECTION_CMDS = ("profile", "control_profile", "mixer_profile", "battery_profile")
SKIP = {"diff", "batch", "save", "defaults", "exit", "dump", "status", "version"}
VERSION_RE = re.compile(r"#\s*INAV/(\S+)\s+([\d.]+)\s+(.*)")


class NotADiff(ValueError):
    pass


def clean(text: str) -> str:
    """Normalise line endings and trailing spaces; otherwise keep the text exactly as pasted."""
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(lines).strip() + "\n"


def info(text: str) -> dict:
    m = VERSION_RE.search(text)
    board = re.search(r"^board_name\s+(\S+)", text, re.M)
    name = re.search(r"^set name\s*=\s*(.*)$", text, re.M)
    return {"firmware": f"INAV {m.group(2)}" if m else "", "target": m.group(1) if m else "",
            "build": m.group(3).strip() if m else "", "board": board.group(1) if board else "",
            "craft_name": name.group(1).strip() if name else ""}


def parse(text: str) -> dict[str, str]:
    """Return {setting key: value}. Keys look like 'set failsafe_procedure' or
    'control_profile 1 › set mc_p_pitch' or 'logic 5' or 'feature GPS'."""
    out: dict[str, str] = {}
    section = ""
    for raw in text.split("\n"):
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        parts = ln.split()
        cmd = parts[0].lower()
        if cmd in SKIP:
            continue
        if cmd in SECTION_CMDS and len(parts) == 2:
            section = f"{cmd} {parts[1]}"
            continue
        if cmd == "set":
            m = re.match(r"set\s+(\S+)\s*=\s*(.*)$", ln)
            if not m:
                continue
            key = f"set {m.group(1)}"
            out[f"{section} › {key}" if section else key] = m.group(2).strip()
        elif cmd in ("feature", "beeper", "blackbox"):
            arg = parts[1] if len(parts) > 1 else ""
            on = not arg.startswith("-")
            out[f"{cmd} {arg.lstrip('-')}"] = "on" if on else "off"
        elif len(parts) >= 2:
            # aux 0 ..., logic 5 ..., serial 3 ..., mmix 0 ..., map ..., resource ..., osd_layout 0 12 ...
            key_n = 3 if cmd in ("osd_layout", "resource") and len(parts) > 3 else 2
            key = " ".join(parts[:key_n])
            prefix = f"{section} › " if section and cmd not in ("serial", "aux", "map", "resource", "logic") else ""
            out[prefix + key] = " ".join(parts[key_n:])
        else:
            out[cmd] = ""
    if len(out) < 3:
        raise NotADiff("This doesn't look like INAV `diff all` output (no settings found). "
                       "In the Configurator CLI tab type `diff all`, then copy everything it prints.")
    return out


def compare(old: dict[str, str], new: dict[str, str]) -> list[dict]:
    rows = []
    for k in sorted(set(old) | set(new)):
        a, b = old.get(k), new.get(k)
        if a == b:
            continue
        rows.append({"key": k, "before": a, "after": b,
                     "change": "added" if a is None else "removed" if b is None else "changed"})
    return rows
