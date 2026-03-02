"""
Telecom Ops Intelligence Agent — main entry point.

Usage:
  # 1. Generate test data first
  python data/generate_test_data.py

  # 2. Interactive investigation mode
  python main.py --interactive

  # 3. Single query
  python main.py --query "Analyze data/pm_counters.csv and data/app_logs.jsonl for anomalies"

  # 4. Direct skill invocation (bypass LLM)
  python main.py --skill detect-anomaly --args '{"pm_file":"data/pm_counters.csv","pod":"ntas-pod-1","metric":"call_failures"}'

  # 5. List available tools
  python main.py --list
"""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from openai import OpenAI
from agent import SkillRegistry, Agent

SKILLS_DIR = Path(__file__).resolve().parent / "skills"

DEFAULT_PROMPT = (
    "I have uploaded two data files:\n"
    "- PM counters: data/pm_counters.csv (telecom performance measurements, 15-min granularity)\n"
    "- Application logs: data/app_logs.jsonl (JSON Lines format)\n\n"
    "Please investigate this data for anomalies. Find what went wrong, "
    "when it happened, correlate PM metrics with log evidence, determine "
    "root causes, and produce a report with actionable recommendations."
)


def build_agent(base_url: str, api_key: str, model: str) -> Agent:
    client = OpenAI(api_key=api_key, base_url=base_url)
    registry = SkillRegistry()

    print(f"Loading skills from: {SKILLS_DIR}")
    registry.load_directory(SKILLS_DIR)
    print(f"Loaded {len(registry)} skill(s).\n")

    return Agent(
        client=client,
        model=model,
        registry=registry,
    )


def interactive_mode(agent: Agent):
    print("=" * 60)
    print("  Telecom Ops Intelligence Agent (type 'quit' to exit)")
    print("=" * 60)
    print(f"\nTip: start with something like:\n  {DEFAULT_PROMPT[:80]}...\n")

    while True:
        try:
            user_input = input("\n[You] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if not user_input or user_input.lower() in ("quit", "exit"):
            print("Bye!")
            break
        result = agent.run(user_input)
        print(f"\n[Agent]\n{result}")


def main():
    parser = argparse.ArgumentParser(description="Telecom Ops Intelligence Agent")
    parser.add_argument("--base-url", default=os.getenv("AGENT_BASE_URL", "http://0.0.0.0:8081/v1"))
    parser.add_argument("--api-key", default=os.getenv("AGENT_API_KEY", "EMPTY"))
    parser.add_argument("--model", default=os.getenv("AGENT_MODEL", "openai/gpt-oss-120b"))
    parser.add_argument("--interactive", action="store_true", help="Interactive chat mode")
    parser.add_argument("--query", type=str, help="Single query to investigate")
    parser.add_argument("--skill", type=str, help="Directly invoke a skill by name")
    parser.add_argument("--args", type=str, help='JSON arguments for --skill')
    parser.add_argument("--list", action="store_true", help="List all available tools")
    parser.add_argument("--auto", action="store_true", help="Run default investigation prompt")
    args = parser.parse_args()

    agent = build_agent(args.base_url, args.api_key, args.model)

    if args.list:
        print("Available Tools:")
        print("-" * 60)
        for skill in agent.registry.list_skills():
            print(f"  {skill.name}")
            desc = skill.description.strip().replace("\n", " ")[:80]
            print(f"    {desc}")
            print(f"    Params: {list(skill.parameters)}")
            print()
        return

    if args.skill:
        kwargs = json.loads(args.args) if args.args else {}
        result = agent.run_with_skill(args.skill, **kwargs)
        print(f"[Result] {result}")
        return

    if args.auto:
        print("[Auto] Running default investigation...\n")
        result = agent.run(DEFAULT_PROMPT)
        print(f"\n[Agent]\n{result}")
        return

    if args.query:
        result = agent.run(args.query)
        print(f"\n[Agent]\n{result}")
        return

    if args.interactive:
        interactive_mode(agent)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
