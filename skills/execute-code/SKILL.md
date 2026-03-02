---
name: execute-code
description: >
  Execute arbitrary Python code in a sandboxed environment with
  pandas, numpy, scipy, and matplotlib available. Use this for
  any custom analysis not covered by other tools — e.g., computing
  time deltas, custom aggregations, or advanced statistical tests.
parameters:
  code:
    type: string
    description: >
      Python code to execute. Use `print()` to produce output.
      Variables `pd`, `np`, `plt`, `scipy` are pre-imported.
      Use `result = ...` to store a final value that will be returned.
    required: true
handler: handler.py
---

# Execute Code

General-purpose code execution sandbox. The agent writes Python code
on the fly to perform analyses that don't fit the other tools.
