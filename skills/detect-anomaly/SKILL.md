---
name: detect-anomaly
description: >
  Run anomaly detection on a single PM metric time series. Supports
  spike detection (Z-score based) and trend detection (linear regression).
  Use this when you suspect a metric has unusual behavior and want to
  confirm with statistical evidence.
parameters:
  pm_file:
    type: string
    description: Path to the PM counters CSV file
    required: true
  pod:
    type: string
    description: Pod name to analyze
    required: true
  metric:
    type: string
    description: Column name of the metric to analyze
    required: true
  method:
    type: string
    description: "'spike' for Z-score spike detection, 'trend' for linear regression trend detection, 'both' to run both."
    default: both
  window:
    type: integer
    description: Rolling window size in number of data points (for spike detection)
    default: 96
  z_threshold:
    type: number
    description: Z-score threshold for spike detection
    default: 3.0
handler: handler.py
---

# Detect Anomaly

Runs statistical anomaly detection on a specified metric for a
specified pod. The agent decides which metric and pod to check
based on prior observations.
