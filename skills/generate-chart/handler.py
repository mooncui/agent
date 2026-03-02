import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np


def execute(
    pm_file: str = None,
    pod: str = None,
    metrics: str = None,
    start: str = None,
    end: str = None,
    chart_type: str = "line",
    title: str = "PM Metrics",
    anomaly_points: str = None,
    output_path: str = "chart_output.png",
) -> str:
    if pm_file is None:
        return json.dumps({"error": "pm_file is required"})

    df = pd.read_csv(pm_file, parse_dates=["timestamp"])

    if pod:
        df = df[df["pod_name"] == pod]
    if start:
        df = df[df["timestamp"] >= pd.Timestamp(start)]
    if end:
        df = df[df["timestamp"] <= pd.Timestamp(end)]

    df = df.sort_values("timestamp")

    if metrics:
        metric_list = [m.strip() for m in metrics.split(",")]
    else:
        metric_list = df.select_dtypes(include="number").columns.tolist()[:4]

    anomaly_ts = []
    if anomaly_points:
        try:
            anomaly_ts = [pd.Timestamp(t) for t in json.loads(anomaly_points)]
        except (json.JSONDecodeError, TypeError):
            pass

    fig, axes = plt.subplots(len(metric_list), 1, figsize=(14, 3.5 * len(metric_list)), sharex=True)
    if len(metric_list) == 1:
        axes = [axes]

    for ax, metric in zip(axes, metric_list):
        ax.plot(df["timestamp"], df[metric], linewidth=0.8, label=metric)

        if anomaly_ts:
            for at in anomaly_ts:
                ax.axvline(x=at, color="red", linestyle="--", alpha=0.6, linewidth=0.8)

        if chart_type == "annotated_ts" and anomaly_ts:
            for at in anomaly_ts:
                closest_idx = (df["timestamp"] - at).abs().idxmin()
                if closest_idx in df.index:
                    val = df.loc[closest_idx, metric]
                    ax.scatter([at], [val], color="red", s=60, zorder=5)

        ax.set_ylabel(metric, fontsize=9)
        ax.legend(loc="upper right", fontsize=8)
        ax.grid(True, alpha=0.3)

    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
    plt.xticks(rotation=30, fontsize=8)
    fig.suptitle(title, fontsize=13, fontweight="bold")
    plt.tight_layout()

    os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
    fig.savefig(output_path, dpi=120, bbox_inches="tight")
    plt.close(fig)

    return json.dumps({
        "status": "ok",
        "chart_type": chart_type,
        "metrics_plotted": metric_list,
        "output_path": os.path.abspath(output_path),
        "anomaly_markers": len(anomaly_ts),
    })
