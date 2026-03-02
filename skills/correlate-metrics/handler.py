import json
import numpy as np
import pandas as pd
from scipy import stats as sp_stats


def execute(
    pm_file: str,
    pod: str = "",
    metric_a: str = "",
    metric_b: str = "",
    start: str = None,
    end: str = None,
) -> str:
    df = pd.read_csv(pm_file, parse_dates=["timestamp"])
    df = df[df["pod_name"] == pod].sort_values("timestamp").reset_index(drop=True)

    if start:
        df = df[df["timestamp"] >= pd.Timestamp(start)]
    if end:
        df = df[df["timestamp"] <= pd.Timestamp(end)]

    for m in (metric_a, metric_b):
        if m not in df.columns:
            return json.dumps({"error": f"Metric '{m}' not found."})

    if len(df) < 5:
        return json.dumps({"error": f"Not enough data points ({len(df)}) for correlation."})

    a = df[metric_a].values.astype(float)
    b = df[metric_b].values.astype(float)

    mask = ~(np.isnan(a) | np.isnan(b))
    a, b = a[mask], b[mask]

    if len(a) < 5:
        return json.dumps({"error": "Not enough valid data points after removing NaNs."})

    r, p_value = sp_stats.pearsonr(a, b)

    if abs(r) >= 0.8:
        strength = "strong"
    elif abs(r) >= 0.5:
        strength = "moderate"
    elif abs(r) >= 0.3:
        strength = "weak"
    else:
        strength = "negligible"

    direction = "positive" if r > 0 else "negative"

    return json.dumps({
        "pod": pod,
        "metric_a": metric_a,
        "metric_b": metric_b,
        "pearson_r": round(r, 4),
        "p_value": round(p_value, 6),
        "strength": strength,
        "direction": direction,
        "data_points": int(len(a)),
        "time_range": [str(df["timestamp"].min()), str(df["timestamp"].max())],
        "interpretation": f"{strength} {direction} correlation (r={r:.3f}, p={p_value:.4f})",
    }, default=str)
