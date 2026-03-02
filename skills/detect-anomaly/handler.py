import json
import numpy as np
import pandas as pd
from scipy import stats as sp_stats


def _detect_spikes(series: pd.Series, timestamps: pd.Series, window: int, z_threshold: float) -> list[dict]:
    if len(series) < window + 1:
        return []

    rolling_mean = series.rolling(window=window, min_periods=window // 2).mean()
    rolling_std = series.rolling(window=window, min_periods=window // 2).std()
    rolling_std = rolling_std.replace(0, np.nan)

    z_scores = ((series - rolling_mean) / rolling_std).fillna(0)
    anomaly_mask = z_scores.abs() > z_threshold

    if not anomaly_mask.any():
        return []

    anomaly_indices = anomaly_mask[anomaly_mask].index.tolist()

    groups = []
    current_group = [anomaly_indices[0]]
    for idx in anomaly_indices[1:]:
        if idx - current_group[-1] <= 2:
            current_group.append(idx)
        else:
            groups.append(current_group)
            current_group = [idx]
    groups.append(current_group)

    spikes = []
    for group in groups:
        start_idx, end_idx = group[0], group[-1]
        segment = series.loc[start_idx:end_idx]
        spikes.append({
            "type": "spike",
            "start": str(timestamps.iloc[start_idx]),
            "end": str(timestamps.iloc[end_idx]),
            "peak_value": round(float(segment.max()), 2),
            "mean_value": round(float(segment.mean()), 2),
            "max_z_score": round(float(z_scores.loc[start_idx:end_idx].abs().max()), 2),
            "duration_points": len(group),
        })

    return spikes


def _detect_trend(series: pd.Series, timestamps: pd.Series) -> dict | None:
    x = np.arange(len(series), dtype=float)
    y = series.values.astype(float)

    mask = ~np.isnan(y)
    if mask.sum() < 10:
        return None

    slope, intercept, r_value, p_value, std_err = sp_stats.linregress(x[mask], y[mask])

    if abs(r_value) < 0.7 or p_value > 0.05:
        return None

    granularity_hours = 0.25  # 15-minute intervals
    slope_per_hour = slope / granularity_hours if granularity_hours else slope

    direction = "increasing" if slope > 0 else "decreasing"

    return {
        "type": "trend",
        "direction": direction,
        "slope_per_hour": round(slope_per_hour, 4),
        "r_squared": round(r_value ** 2, 4),
        "p_value": round(p_value, 6),
        "start_value": round(float(y[mask][0]), 2),
        "end_value": round(float(y[mask][-1]), 2),
        "start_time": str(timestamps.iloc[0]),
        "end_time": str(timestamps.iloc[len(timestamps) - 1]),
    }


def execute(
    pm_file: str,
    pod: str = "",
    metric: str = "",
    method: str = "both",
    window: int = 96,
    z_threshold: float = 3.0,
) -> str:
    df = pd.read_csv(pm_file, parse_dates=["timestamp"])
    df = df[df["pod_name"] == pod].sort_values("timestamp").reset_index(drop=True)

    if metric not in df.columns:
        return json.dumps({"error": f"Metric '{metric}' not found. Available: {df.select_dtypes('number').columns.tolist()}"})

    if len(df) == 0:
        return json.dumps({"error": f"No data for pod '{pod}'."})

    series = df[metric]
    timestamps = df["timestamp"]

    results = {
        "pod": pod,
        "metric": metric,
        "data_points": len(series),
        "overall_stats": {
            "mean": round(float(series.mean()), 2),
            "std": round(float(series.std()), 2),
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
            "p95": round(float(series.quantile(0.95)), 2),
            "p99": round(float(series.quantile(0.99)), 2),
        },
        "anomalies": [],
    }

    if method in ("spike", "both"):
        spikes = _detect_spikes(series, timestamps, window, z_threshold)
        results["anomalies"].extend(spikes)

    if method in ("trend", "both"):
        trend = _detect_trend(series, timestamps)
        if trend:
            results["anomalies"].append(trend)

    results["anomaly_count"] = len(results["anomalies"])
    return json.dumps(results, default=str)
