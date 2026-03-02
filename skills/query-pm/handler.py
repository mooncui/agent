import json
import pandas as pd


def execute(
    pm_file: str,
    pod: str = "*",
    metrics: str = "*",
    start: str = None,
    end: str = None,
    agg: str = "describe",
    limit: int = 50,
) -> str:
    df = pd.read_csv(pm_file, parse_dates=["timestamp"])

    if pod and pod != "*":
        df = df[df["pod_name"] == pod]

    if start:
        df = df[df["timestamp"] >= pd.Timestamp(start)]
    if end:
        df = df[df["timestamp"] <= pd.Timestamp(end)]

    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    if metrics and metrics != "*":
        selected = [m.strip() for m in metrics.split(",")]
        selected = [m for m in selected if m in numeric_cols]
    else:
        selected = numeric_cols

    if not selected:
        return json.dumps({"error": "No matching numeric metrics found."})

    base_info = {
        "rows": len(df),
        "pods": sorted(df["pod_name"].unique().tolist()) if "pod_name" in df.columns else [],
        "time_range": [str(df["timestamp"].min()), str(df["timestamp"].max())] if len(df) > 0 else [],
        "metrics_available": numeric_cols,
    }

    if agg == "describe":
        stats = df.groupby("pod_name")[selected].describe().round(2)
        desc_dict = {}
        for pod_name in stats.index:
            desc_dict[pod_name] = {}
            for metric in selected:
                if metric in stats.columns.get_level_values(0):
                    desc_dict[pod_name][metric] = stats.loc[pod_name, metric].to_dict()
        return json.dumps({"info": base_info, "statistics": desc_dict}, default=str)

    if agg == "raw":
        subset = df[["timestamp", "pod_name"] + selected].head(limit)
        records = subset.to_dict(orient="records")
        return json.dumps({"info": base_info, "data": records}, default=str)

    if agg in ("mean", "max", "min", "sum"):
        grouped = getattr(df.groupby("pod_name")[selected], agg)().round(2)
        return json.dumps(
            {"info": base_info, "aggregation": agg, "result": grouped.to_dict()},
            default=str,
        )

    return json.dumps({"error": f"Unknown aggregation mode: {agg}"})
