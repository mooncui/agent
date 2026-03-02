"""
Simplified Drain-like log template extraction.

Groups similar log lines by replacing variable tokens (numbers, IPs,
UUIDs, hex strings) with <*> placeholders, then counts occurrences
of each template.
"""

import json
import re
from collections import Counter
from datetime import datetime


VARIABLE_PATTERNS = [
    (re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d+)?\b"), "<IP>"),
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<UUID>"),
    (re.compile(r"\b[0-9a-f]{16,}\b", re.I), "<HEX>"),
    (re.compile(r"\b\d+(\.\d+)?(ms|MB|GB|KB|s|%)\b"), "<NUM>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}[.\d]*Z?\b"), "<TS>"),
    (re.compile(r"=\d+[./]?\d*"), "=<*>"),
    (re.compile(r"\b\d+\b"), "<*>"),
]


def _templatize(message: str) -> str:
    t = message
    for pattern, replacement in VARIABLE_PATTERNS:
        t = pattern.sub(replacement, t)
    return t


def _parse_ts(ts_str: str) -> datetime:
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(ts_str, fmt)
        except ValueError:
            continue
    return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))


def execute(
    log_file: str,
    pod: str = "*",
    start: str = "",
    end: str = "",
    level: str = "ERROR,WARN",
    top_n: int = 10,
) -> str:
    entries = []
    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    if pod and pod != "*":
        entries = [e for e in entries if e.get("pod") == pod]

    if level and level != "*":
        allowed = {l.strip().upper() for l in level.split(",")}
        entries = [e for e in entries if e.get("level", "").upper() in allowed]

    if start:
        start_dt = _parse_ts(start) if "T" in start else datetime.fromisoformat(start)
        entries = [e for e in entries if _parse_ts(e["timestamp"]) >= start_dt]

    if end:
        end_dt = _parse_ts(end) if "T" in end else datetime.fromisoformat(end)
        entries = [e for e in entries if _parse_ts(e["timestamp"]) <= end_dt]

    templates = Counter()
    template_samples = {}
    template_levels = {}
    template_loggers = {}

    for e in entries:
        msg = e.get("message", "")
        tpl = _templatize(msg)
        templates[tpl] += 1
        if tpl not in template_samples:
            template_samples[tpl] = msg
            template_levels[tpl] = e.get("level", "")
            template_loggers[tpl] = e.get("logger", "")

    top_clusters = []
    for tpl, count in templates.most_common(top_n):
        top_clusters.append({
            "template": tpl,
            "count": count,
            "level": template_levels.get(tpl, ""),
            "logger": template_loggers.get(tpl, ""),
            "sample": template_samples.get(tpl, ""),
        })

    return json.dumps({
        "time_window": [start, end],
        "pod": pod,
        "total_logs_in_window": len(entries),
        "unique_templates": len(templates),
        "top_clusters": top_clusters,
    }, default=str)
