# Telecom Ops Intelligence Agent

An LLM-driven AI Agent that autonomously investigates telecom network
anomalies by cross-analyzing PM (Performance Measurement) counter data
and application logs.

## What Problem Does It Solve

Telecom operations engineers troubleshoot network issues by manually
switching between Grafana dashboards (PM metrics) and Kibana (logs),
correlating data across tools by hand. This process takes 30 minutes
to several hours per incident.

This Agent automates the entire investigation: upload a PM CSV and a
log file, and it autonomously detects anomalies, searches logs for
root causes, verifies causal relationships, and produces an actionable
report — in minutes instead of hours.

## Key Design: Agent, Not Workflow

This is **not** a fixed pipeline. The Agent uses 7 atomic tools and an
LLM brain (ReAct loop) to decide what to investigate next based on
what it observes:

- It **selects which metrics** to check based on statistical overview
- It **forms hypotheses** ("CPU spike might cause call failures")
- It **tests hypotheses** by querying logs in the relevant time window
- It **verifies causality** by checking temporal ordering of events
- It **adapts** — if one lead is inconclusive, it tries another angle
- It **knows when to stop** investigating obvious cases

Different data → different investigation paths. Same data → may even
produce different investigation orders (but same conclusions).

## Architecture

```
User: "Analyze these PM and log files for anomalies"
         │
         ▼
┌─────────────────────────────┐
│  Orchestrator (LLM + ReAct) │ ← Decides what to do next
│  max 25 reasoning rounds    │
└──┬──┬──┬──┬──┬──┬──┬───────┘
   │  │  │  │  │  │  │
   ▼  ▼  ▼  ▼  ▼  ▼  ▼
 7 Atomic Tools (Skills):
 ├── query-pm           Query/filter/aggregate PM CSV data
 ├── search-logs        Search/filter log entries
 ├── detect-anomaly     Statistical anomaly detection (spike/trend)
 ├── correlate-metrics  Pearson correlation between metrics
 ├── cluster-logs       Drain-like log template clustering
 ├── execute-code       Sandboxed Python for custom analysis
 └── generate-chart     Matplotlib visualization
```

## Demo Scenario

Test data includes 14 days of PM counters (2 pods, 15-min granularity)
and ~10,000 log entries with 3 injected anomaly scenarios:

| # | PM Signal | Log Evidence | Root Cause |
|---|-----------|-------------|------------|
| 1 | call_failures spike, CPU >95% | thread pool exhausted → SIP INVITE timeout | Traffic surge exceeded thread pool capacity |
| 2 | memory linear growth to 2GB | GC pause warnings increasing | Java heap memory leak |
| 3 | response_time spike to 850ms | SIP REGISTER burst 1250/min | Registration storm from misconfigured subnet |

## Quick Start

```bash
cd agent
pip install -r requirements.txt

# Generate test data
python data/generate_test_data.py

# Run full auto-investigation
python main.py --auto

# Interactive mode
python main.py --interactive

# List all available tools
python main.py --list
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| AGENT_BASE_URL | http://0.0.0.0:8081/v1 | LLM API endpoint |
| AGENT_API_KEY | EMPTY | API key |
| AGENT_MODEL | openai/gpt-oss-120b | Model name |
