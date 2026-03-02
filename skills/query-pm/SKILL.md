---
name: query-pm
description: >
  Query PM (Performance Measurement) counter data from a CSV file.
  Supports filtering by pod, metric, time range and aggregation.
  Use this to explore what data is available, get statistics for
  specific metrics, or retrieve raw values in a time window.
parameters:
  pm_file:
    type: string
    description: Path to the PM counters CSV file
    required: true
  pod:
    type: string
    description: "Pod name filter (exact match). Use '*' or omit for all pods."
    default: "*"
  metrics:
    type: string
    description: "Comma-separated metric column names, or '*' for all numeric columns."
    default: "*"
  start:
    type: string
    description: "Start timestamp filter (ISO format, e.g. '2026-02-10 14:00:00'). Omit for no lower bound."
  end:
    type: string
    description: "End timestamp filter (ISO format). Omit for no upper bound."
  agg:
    type: string
    description: "Aggregation mode: 'raw' returns rows, 'describe' returns statistics, 'mean'/'max'/'min'/'sum' returns grouped aggregation."
    default: describe
  limit:
    type: integer
    description: Max rows to return in raw mode
    default: 50
handler: handler.py
---

# Query PM Data

Flexible query tool for PM counter CSV files. The agent uses this to
understand data shape, get statistical summaries, or drill into
specific time windows.
