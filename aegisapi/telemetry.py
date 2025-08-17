# aegisapi/telemetry.py
from __future__ import annotations
from typing import Dict, Any, List, Optional
from pathlib import Path
import xml.etree.ElementTree as ET
import json
import re

# --- your original constants (unchanged) ---
TELEMETRY_DIR = Path("data")
TELEMETRY_FILE = TELEMETRY_DIR / "telemetry.jsonl"

# --- your original functions (unchanged behaviour) ---
def log_event(event: Dict[str, Any]) -> None:
    TELEMETRY_DIR.mkdir(parents=True, exist_ok=True)
    with open(TELEMETRY_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

def load_events() -> List[Dict[str, Any]]:
    if not TELEMETRY_FILE.exists():
        return []
    out: List[Dict[str, Any]] = []
    with open(TELEMETRY_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out

# --- added helpers for agentic loop ---
def _guess_http_attrs(text: str) -> Dict[str, Any]:
    """Heuristics to extract method/endpoint/status_code from error blobs."""
    out: Dict[str, Any] = {}
    m = re.search(r"\b(GET|POST|PATCH|DELETE)\b\s+(/[^\s\"']+)", text)
    if m:
        out["method"], out["endpoint"] = m.group(1), m.group(2)
    sc = re.search(r"\bstatus[_ ]?code\b[^0-9]*(\d{3})", text, re.I)
    if sc:
        out["status_code"] = int(sc.group(1))
    return out

def parse_junit(junit_path: Path) -> List[Dict[str, Any]]:
    """Read a JUnit XML file and produce normalized event dicts."""
    events: List[Dict[str, Any]] = []
    if not junit_path.exists():
        return events
    root = ET.parse(junit_path).getroot()
    for tc in root.iter("testcase"):
        nodeid = f"{tc.attrib.get('classname','')}::{tc.attrib.get('name','')}"
        duration_ms = float(tc.attrib.get("time", "0")) * 1000.0
        status = "passed"
        error_type: Optional[str] = None
        error_msg: Optional[str] = None
        blob = ""

        for tag in ("failure", "error"):
            el = tc.find(tag)
            if el is not None:
                status = "failed"
                error_type = el.attrib.get("type")
                error_msg = (el.attrib.get("message") or "").strip()
                blob = el.text or ""
                break

        attrs = _guess_http_attrs(" ".join([nodeid, error_msg or "", blob]))
        events.append({
            "test": nodeid,
            "nodeid": nodeid,
            "status": status,
            "duration_ms": duration_ms,
            "error_type": error_type,
            "error_msg": error_msg,
            "endpoint": attrs.get("endpoint"),
            "method": attrs.get("method"),
            "status_code": attrs.get("status_code"),
        })
    return events

def append_events(events: List[Dict[str, Any]]) -> None:
    """Append many events to telemetry.jsonl."""
    for e in events:
        log_event(e)