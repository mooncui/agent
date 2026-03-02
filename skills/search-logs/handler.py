import json
import re
from collections import Counter
from datetime import datetime


def _parse_ts(ts_str: str) -> datetime:
    for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(ts_str, fmt)
        except ValueError:
            continue
    return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))


def _load_logs(log_file: str) -> list[dict]:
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
    return entries


def execute(
    log_file: str,
    pod: str = "*",
    level: str = "*",
    start: str = None,
    end: str = None,
    keyword: str = None,
    sort: str = "asc",
    limit: int = 30,
    mode: str = "entries",
) -> str:
    entries = _load_logs(log_file)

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

    if keyword:
        pattern = re.compile(keyword, re.IGNORECASE)
        entries = [e for e in entries if pattern.search(e.get("message", ""))]

    reverse = sort.lower() == "desc"
    entries.sort(key=lambda e: e.get("timestamp", ""), reverse=reverse)

    if mode == "stats":
        level_counts = Counter(e.get("level", "UNKNOWN") for e in entries)
        logger_counts = Counter(e.get("logger", "unknown") for e in entries)
        return json.dumps({
            "total_matching": len(entries),
            "level_distribution": dict(level_counts.most_common(20)),
            "top_loggers": dict(logger_counts.most_common(15)),
        })

    truncated = entries[:limit]
    return json.dumps({
        "total_matching": len(entries),
        "returned": len(truncated),
        "entries": truncated,
    }, default=str)
