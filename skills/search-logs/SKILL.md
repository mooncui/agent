---
name: search-logs
description: >
  Search application log entries from a JSON-Lines file. Supports
  filtering by pod, log level, time range, and keyword/regex pattern.
  Use this to find relevant log messages for a specific incident,
  get log level distribution, or look for error patterns.
parameters:
  log_file:
    type: string
    description: Path to the application logs JSON-Lines file
    required: true
  pod:
    type: string
    description: "Pod name filter. Use '*' or omit for all pods."
    default: "*"
  level:
    type: string
    description: "Comma-separated log levels to include, e.g. 'ERROR,WARN'. Omit for all levels."
    default: "*"
  start:
    type: string
    description: "Start timestamp filter (ISO format). Omit for no lower bound."
  end:
    type: string
    description: "End timestamp filter (ISO format). Omit for no upper bound."
  keyword:
    type: string
    description: "Keyword or regex pattern to search in log message field. Case-insensitive."
  sort:
    type: string
    description: "'asc' or 'desc' by timestamp"
    default: asc
  limit:
    type: integer
    description: Max number of log entries to return
    default: 30
  mode:
    type: string
    description: "'entries' returns individual log lines, 'stats' returns level/logger distribution counts."
    default: entries
handler: handler.py
---

# Search Logs

Flexible log search tool. The agent uses this to find error messages
in specific time windows, check log level distributions, or search
for particular keywords related to an investigation hypothesis.
