"""
Generate realistic telecom PM counter data (CSV) and application log
data (JSON Lines) with three injected anomaly scenarios:

  ANO-1: Thread pool exhaustion → SIP INVITE timeout → call failures
         (pod-1, Feb 10 14:00–16:00)

  ANO-2: Memory leak with increasing GC pressure
         (pod-2, gradual over 14 days)

  ANO-3: SIP REGISTER storm → response time spike
         (pod-1, Feb 7 03:00–03:15)

Usage:
  python generate_test_data.py
  # Produces: pm_counters.csv, app_logs.jsonl
"""

import csv
import json
import random
import math
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

OUTPUT_DIR = Path(__file__).parent
PM_FILE = OUTPUT_DIR / "pm_counters.csv"
LOG_FILE = OUTPUT_DIR / "app_logs.jsonl"

PODS = ["ntas-pod-1", "ntas-pod-2"]
START = datetime(2026, 2, 1, 0, 0, 0)
END = datetime(2026, 2, 15, 0, 0, 0)
INTERVAL = timedelta(minutes=15)

# Anomaly time windows
ANO1_START = datetime(2026, 2, 10, 14, 0)
ANO1_END = datetime(2026, 2, 10, 16, 0)
ANO3_START = datetime(2026, 2, 7, 3, 0)
ANO3_END = datetime(2026, 2, 7, 3, 15)

PM_COLUMNS = [
    "timestamp", "pod_name",
    "cpu_usage_pct", "memory_usage_mb",
    "call_attempts", "call_success", "call_failures",
    "sip_invite_count", "sip_register_count",
    "response_time_ms", "active_sessions",
    "gc_pause_ms",
]


def _diurnal(ts: datetime) -> float:
    """Simulate diurnal traffic pattern: higher during day, lower at night."""
    hour = ts.hour + ts.minute / 60
    return 0.6 + 0.4 * math.sin(math.pi * (hour - 6) / 12) if 6 <= hour <= 18 else 0.5


def _in_window(ts, start, end):
    return start <= ts <= end


def _anomaly_intensity(ts, start, end):
    """Ramp up intensity from 0 to 1 over the first quarter, hold, ramp down."""
    total = (end - start).total_seconds()
    elapsed = (ts - start).total_seconds()
    frac = elapsed / total
    if frac < 0.2:
        return frac / 0.2
    if frac > 0.85:
        return (1 - frac) / 0.15
    return 1.0


def generate_pm_row(ts: datetime, pod: str, day_index: int) -> dict:
    """Generate one PM row with baseline + anomaly injection."""
    traffic = _diurnal(ts)
    noise = lambda scale=1.0: random.gauss(0, scale)

    base_cpu = 30 + 10 * traffic + noise(3)
    base_memory = 1000 + noise(20)
    base_attempts = int(5000 * traffic + noise(100))
    base_failures = max(0, int(15 + noise(5)))
    base_success = max(0, base_attempts - base_failures)
    base_sip_invite = int(base_attempts * 0.9 + noise(50))
    base_sip_register = int(1200 * traffic + noise(80))
    base_rt = 45 + 5 * traffic + noise(3)
    base_sessions = int(300 * traffic + noise(15))
    base_gc = max(1, 10 + noise(3))

    row = {
        "cpu_usage_pct": base_cpu,
        "memory_usage_mb": base_memory,
        "call_attempts": base_attempts,
        "call_success": base_success,
        "call_failures": base_failures,
        "sip_invite_count": base_sip_invite,
        "sip_register_count": base_sip_register,
        "response_time_ms": base_rt,
        "active_sessions": base_sessions,
        "gc_pause_ms": base_gc,
    }

    # ANO-1: pod-1, CPU spike + call failures (Feb 10 14:00-16:00)
    if pod == "ntas-pod-1" and _in_window(ts, ANO1_START, ANO1_END):
        intensity = _anomaly_intensity(ts, ANO1_START, ANO1_END)
        row["cpu_usage_pct"] = 92 + 6 * intensity + noise(1)
        row["call_failures"] = int(200 + 150 * intensity + noise(20))
        row["call_success"] = max(0, row["call_attempts"] - row["call_failures"])
        row["response_time_ms"] = 200 + 300 * intensity + noise(30)
        row["sip_invite_count"] = int(row["sip_invite_count"] * 1.3)

    # ANO-2: pod-2, memory leak (gradual over 14 days)
    if pod == "ntas-pod-2":
        hours_elapsed = day_index * 24 + ts.hour + ts.minute / 60
        leak = 3.2 * hours_elapsed  # 3.2 MB/hour
        row["memory_usage_mb"] = min(2048, 980 + leak + noise(5))
        if row["memory_usage_mb"] > 1600:
            gc_extra = (row["memory_usage_mb"] - 1600) / 400 * 600
            row["gc_pause_ms"] = base_gc + gc_extra + noise(20)

    # ANO-3: pod-1, register storm + response time spike (Feb 7 03:00-03:15)
    if pod == "ntas-pod-1" and _in_window(ts, ANO3_START, ANO3_END):
        intensity = _anomaly_intensity(ts, ANO3_START, ANO3_END)
        row["sip_register_count"] = int(6000 * intensity + noise(200))
        row["response_time_ms"] = 400 + 450 * intensity + noise(40)
        row["cpu_usage_pct"] = min(99, 75 + 20 * intensity + noise(2))

    # Clamp values
    row["cpu_usage_pct"] = round(max(0, min(100, row["cpu_usage_pct"])), 1)
    row["memory_usage_mb"] = round(max(100, row["memory_usage_mb"]), 0)
    row["call_attempts"] = max(0, row["call_attempts"])
    row["call_success"] = max(0, row["call_success"])
    row["call_failures"] = max(0, row["call_failures"])
    row["sip_invite_count"] = max(0, row["sip_invite_count"])
    row["sip_register_count"] = max(0, row["sip_register_count"])
    row["response_time_ms"] = round(max(1, row["response_time_ms"]), 1)
    row["active_sessions"] = max(0, row["active_sessions"])
    row["gc_pause_ms"] = round(max(1, row["gc_pause_ms"]), 1)

    return row


# --------------- Log Generation ---------------

LOG_TEMPLATES_NORMAL = [
    ("INFO", "sip.InviteHandler", "SIP INVITE processed successfully, callId={call_id}, duration={dur}ms"),
    ("INFO", "sip.RegisterHandler", "REGISTER from {ip}:{port} accepted, expires={exp}s"),
    ("INFO", "session.Manager", "Session created for callId={call_id}, allocated media on port {port}"),
    ("INFO", "session.Manager", "Session terminated normally, callId={call_id}, duration={dur}s"),
    ("INFO", "health.Checker", "Health check passed, uptime={uptime}h, active_sessions={sessions}"),
    ("DEBUG", "db.ConnectionPool", "Connection acquired from pool, active={active}/{max}"),
    ("INFO", "config.Loader", "Configuration reloaded, version={version}"),
]

LOG_TEMPLATES_ANO1 = [
    ("WARN", "thread.pool", "Worker thread pool exhausted, active={active}/{max}, queued={queued}"),
    ("ERROR", "sip.InviteHandler", "SIP INVITE transaction timeout after {timeout}ms, callId={call_id}, peer={ip}:{port}"),
    ("ERROR", "sip.InviteHandler", "Failed to allocate media resource, reason=pool_full, callId={call_id}"),
    ("WARN", "load.Monitor", "System load critical: cpu={cpu}%, active_threads={threads}"),
    ("ERROR", "session.Manager", "Session setup failed, callId={call_id}, reason=resource_exhaustion"),
]

LOG_TEMPLATES_ANO2 = [
    ("WARN", "jvm.gc", "GC pause exceeded threshold: {pause}ms (limit=500ms), heap_used={heap_used}GB/{heap_max}GB"),
    ("WARN", "jvm.gc", "Full GC triggered, freed {freed}MB, heap_used={heap_used}GB/{heap_max}GB"),
    ("WARN", "memory.Monitor", "Heap usage at {pct}%, approaching container limit"),
]

LOG_TEMPLATES_ANO3 = [
    ("WARN", "sip.RegisterHandler", "Abnormal REGISTER burst detected, rate={rate}/min from subnet {subnet}"),
    ("WARN", "sip.RegisterHandler", "REGISTER rate limiting activated for {subnet}, dropping excess requests"),
    ("WARN", "load.Monitor", "Response time degraded: avg={avg}ms (threshold=100ms)"),
]


def _rand_ip():
    return f"10.0.{random.randint(1,10)}.{random.randint(1,254)}"


def _rand_call_id():
    return f"{''.join(random.choices('abcdef0123456789', k=12))}"


def _format_log(ts, pod, level, logger, message):
    return {
        "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%S.") + f"{random.randint(0,999):03d}Z",
        "pod": pod,
        "level": level,
        "logger": logger,
        "message": message,
    }


def generate_normal_logs(ts: datetime, pod: str, count: int) -> list[dict]:
    logs = []
    for _ in range(count):
        offset = timedelta(seconds=random.randint(0, 899))
        log_ts = ts + offset
        level, logger, template = random.choice(LOG_TEMPLATES_NORMAL)
        msg = template.format(
            call_id=_rand_call_id(), dur=random.randint(10, 500),
            ip=_rand_ip(), port=random.choice([5060, 5061]),
            exp=random.choice([3600, 7200]), uptime=random.randint(1, 720),
            sessions=random.randint(100, 400), active=random.randint(5, 30),
            max=50, version=f"v{random.randint(1,5)}.{random.randint(0,9)}",
        )
        logs.append(_format_log(log_ts, pod, level, logger, msg))
    return logs


def generate_ano1_logs(ts: datetime, intensity: float) -> list[dict]:
    logs = []
    n_errors = int(20 * intensity)
    for _ in range(n_errors):
        offset = timedelta(seconds=random.randint(0, 899))
        log_ts = ts + offset
        level, logger, template = random.choice(LOG_TEMPLATES_ANO1)
        msg = template.format(
            active=200, max=200, queued=random.randint(100, 500),
            timeout=random.randint(30000, 35000), call_id=_rand_call_id(),
            ip=_rand_ip(), port=5060, cpu=random.randint(93, 99),
            threads=200,
        )
        logs.append(_format_log(log_ts, "ntas-pod-1", level, logger, msg))
    return logs


def generate_ano2_logs(ts: datetime, memory_mb: float) -> list[dict]:
    logs = []
    if memory_mb < 1400:
        return logs
    gc_prob = min(0.9, (memory_mb - 1400) / 600)
    if random.random() < gc_prob:
        heap_used = round(memory_mb / 1024, 1)
        for level, logger, template in LOG_TEMPLATES_ANO2:
            if random.random() < 0.4:
                offset = timedelta(seconds=random.randint(0, 899))
                msg = template.format(
                    pause=random.randint(500, 2000),
                    heap_used=heap_used, heap_max=2.0,
                    freed=random.randint(10, 100),
                    pct=round(memory_mb / 2048 * 100, 0),
                )
                logs.append(_format_log(ts + offset, "ntas-pod-2", level, logger, msg))
    return logs


def generate_ano3_logs(ts: datetime, intensity: float) -> list[dict]:
    logs = []
    n = int(8 * intensity)
    for _ in range(n):
        offset = timedelta(seconds=random.randint(0, 899))
        log_ts = ts + offset
        level, logger, template = random.choice(LOG_TEMPLATES_ANO3)
        msg = template.format(
            rate=random.randint(1000, 1500),
            subnet="10.0.3.0/24",
            avg=random.randint(400, 900),
        )
        logs.append(_format_log(log_ts, "ntas-pod-1", level, logger, msg))
    return logs


def main():
    print("Generating PM counters...")
    pm_rows = []
    ts = START
    while ts < END:
        day_index = (ts - START).days
        for pod in PODS:
            row = generate_pm_row(ts, pod, day_index)
            row["timestamp"] = ts.strftime("%Y-%m-%d %H:%M:%S")
            row["pod_name"] = pod
            pm_rows.append(row)
        ts += INTERVAL

    with open(PM_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=PM_COLUMNS)
        writer.writeheader()
        for row in pm_rows:
            writer.writerow({col: row[col] for col in PM_COLUMNS})
    print(f"  Written {len(pm_rows)} rows to {PM_FILE}")

    print("Generating application logs...")
    all_logs = []
    ts = START
    while ts < END:
        for pod in PODS:
            normal_count = random.randint(3, 8)
            all_logs.extend(generate_normal_logs(ts, pod, normal_count))

        # ANO-1 logs
        if _in_window(ts, ANO1_START, ANO1_END):
            intensity = _anomaly_intensity(ts, ANO1_START, ANO1_END)
            all_logs.extend(generate_ano1_logs(ts, intensity))

        # ANO-2 logs (check pod-2 memory at this timestamp)
        day_index = (ts - START).days
        hours_elapsed = day_index * 24 + ts.hour + ts.minute / 60
        mem_mb = 980 + 3.2 * hours_elapsed
        all_logs.extend(generate_ano2_logs(ts, mem_mb))

        # ANO-3 logs
        if _in_window(ts, ANO3_START, ANO3_END):
            intensity = _anomaly_intensity(ts, ANO3_START, ANO3_END)
            all_logs.extend(generate_ano3_logs(ts, intensity))

        ts += INTERVAL

    all_logs.sort(key=lambda e: e["timestamp"])

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        for entry in all_logs:
            f.write(json.dumps(entry) + "\n")
    print(f"  Written {len(all_logs)} entries to {LOG_FILE}")

    # Summary
    level_counts = {}
    for e in all_logs:
        lvl = e["level"]
        level_counts[lvl] = level_counts.get(lvl, 0) + 1
    print(f"\n  Log level distribution: {level_counts}")
    print("Done!")


if __name__ == "__main__":
    main()
