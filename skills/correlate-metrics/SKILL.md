---
name: correlate-metrics
description: >
  Compute Pearson correlation between two PM metrics for a given pod
  and optional time window. Use this to check if two metrics move
  together (e.g., does CPU usage correlate with call failures?).
parameters:
  pm_file:
    type: string
    description: Path to the PM counters CSV file
    required: true
  pod:
    type: string
    description: Pod name to analyze
    required: true
  metric_a:
    type: string
    description: First metric column name
    required: true
  metric_b:
    type: string
    description: Second metric column name
    required: true
  start:
    type: string
    description: Optional start timestamp to narrow the window
  end:
    type: string
    description: Optional end timestamp to narrow the window
handler: handler.py
---

# Correlate Metrics

Computes correlation between two metrics. Helps the agent verify
whether observed co-occurrences are statistically meaningful.
