---
name: cluster-logs
description: >
  Cluster log messages in a given time window into templates using
  a Drain-like algorithm. Groups similar log lines together and
  counts occurrences. Use this to summarize what happened in a
  specific incident window instead of reading thousands of raw logs.
parameters:
  log_file:
    type: string
    description: Path to the application logs JSON-Lines file
    required: true
  pod:
    type: string
    description: "Pod name filter. '*' for all pods."
    default: "*"
  start:
    type: string
    description: Start of time window (ISO format)
    required: true
  end:
    type: string
    description: End of time window (ISO format)
    required: true
  level:
    type: string
    description: "Comma-separated log levels to include. Default: 'ERROR,WARN'"
    default: "ERROR,WARN"
  top_n:
    type: integer
    description: Number of top clusters to return
    default: 10
handler: handler.py
---

# Cluster Logs

Extracts log templates and groups similar messages. Useful for
quickly understanding the dominant error patterns in an incident
window without reading every line.
