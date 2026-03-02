---
name: generate-chart
description: >
  Generate a chart (PNG image) from PM data or custom data. Supports
  line charts, bar charts, scatter plots, heatmaps, and annotated
  time-series with anomaly markers. Use this to visualize findings.
parameters:
  pm_file:
    type: string
    description: Path to the PM counters CSV file (optional if using custom data via code)
  pod:
    type: string
    description: Pod name to plot
  metrics:
    type: string
    description: Comma-separated metric names to plot
  start:
    type: string
    description: Start timestamp
  end:
    type: string
    description: End timestamp
  chart_type:
    type: string
    description: "'line', 'bar', 'scatter', 'heatmap', or 'annotated_ts' (time series with anomaly markers)"
    default: line
  title:
    type: string
    description: Chart title
    default: "PM Metrics"
  anomaly_points:
    type: string
    description: "JSON list of anomaly timestamps to mark on the chart, e.g. '[\"2026-02-10 14:00\"]'"
  output_path:
    type: string
    description: Where to save the PNG file
    default: chart_output.png
handler: handler.py
---

# Generate Chart

Creates visualizations for the agent's findings. The agent decides
what to plot based on its investigation.
