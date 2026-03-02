"""
Agent: LLM-driven investigator with ReAct-style tool-calling loop.

The agent does NOT follow a fixed workflow. It observes data, forms
hypotheses, picks tools to test them, and adapts its investigation
path based on intermediate findings.
"""

import json
from openai import OpenAI
from .registry import SkillRegistry

SYSTEM_PROMPT = """\
You are a telecom operations intelligence agent. Your job is to analyze
PM (Performance Measurement) counter data and application logs to find
anomalies, determine root causes, and produce an actionable report.

## How to investigate

1. **Start by understanding the data.** Use query-pm and search-logs to
   get an overview: what metrics exist, what pods, what time range,
   how many log entries, what log levels are present.

2. **Hunt for anomalies.** Use detect-anomaly on metrics that look
   suspicious from the overview (e.g., high max/mean ratio, high
   variance). Do NOT blindly scan every metric — be selective.

3. **Follow the evidence.** When you find a PM anomaly, search logs in
   that exact time window and pod for ERROR/WARN entries. Look for
   the EARLIEST abnormal log — that is likely closest to the root cause.

4. **Verify causality.** Check temporal ordering: if log event A appears
   before PM metric B degrades, A likely caused B. Cross-check with
   correlate-metrics if needed.

5. **Explore alternatives.** If your first hypothesis doesn't hold,
   try a different angle. Check other pods, widen the time window,
   or search for different log keywords.

6. **Know when to stop.** Once you have a clear causal chain with
   supporting evidence from both PM and logs, move on. Don't
   over-investigate obvious cases.

7. **Produce output.** Generate charts for key findings, then write
   a structured root-cause report with recommendations.

## Important rules

- Think step by step. Explain your reasoning before each tool call.
- Each investigation path may be different — adapt to what you find.
- Always ground conclusions in data (cite specific values and timestamps).
- Use execute-code for any analysis not covered by other tools.
- When done, present a final Markdown report covering all findings.
"""


class Agent:
    def __init__(
        self,
        client: OpenAI,
        model: str,
        registry: SkillRegistry,
        system_prompt: str = "",
        max_rounds: int = 25,
        verbose: bool = True,
    ):
        self.client = client
        self.model = model
        self.registry = registry
        self.system_prompt = system_prompt or SYSTEM_PROMPT
        self.max_rounds = max_rounds
        self.verbose = verbose

    def run(self, user_message: str) -> str:
        messages = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.append({"role": "user", "content": user_message})

        tools = self.registry.to_openai_tools()
        if not tools:
            return self._chat_no_tools(messages)

        for round_idx in range(self.max_rounds):
            if self.verbose:
                print(f"\n--- Round {round_idx + 1} ---")

            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
            )
            msg = resp.choices[0].message

            if not msg.tool_calls:
                if self.verbose:
                    print(f"[Agent] Final answer (round {round_idx + 1})")
                return msg.content or ""

            messages.append(msg)

            for call in msg.tool_calls:
                result = self._execute_tool_call(call)
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": result,
                })

        return self._force_final_answer(messages)

    def run_with_skill(self, skill_name: str, **kwargs) -> str:
        skill = self.registry.get(skill_name)
        if skill is None:
            raise ValueError(f"Skill '{skill_name}' not found in registry.")
        return skill.execute(**kwargs)

    def _execute_tool_call(self, call) -> str:
        fn_name = call.function.name
        skill = self.registry.get(fn_name)
        if skill is None:
            return json.dumps({"error": f"Unknown skill: {fn_name}"})

        try:
            args = json.loads(call.function.arguments)
        except json.JSONDecodeError:
            return json.dumps({"error": f"Invalid arguments JSON for {fn_name}"})

        if self.verbose:
            print(f"  [Tool] {fn_name}({json.dumps(args, ensure_ascii=False)[:120]})")

        try:
            result = skill.execute(**args)
            if self.verbose:
                preview = str(result)[:200]
                print(f"  [Result] {preview}...")
            return str(result)
        except Exception as e:
            err = f"Skill '{fn_name}' error: {e}"
            if self.verbose:
                print(f"  [Error] {err}")
            return json.dumps({"error": err})

    def _chat_no_tools(self, messages: list) -> str:
        resp = self.client.chat.completions.create(
            model=self.model, messages=messages
        )
        return resp.choices[0].message.content or ""

    def _force_final_answer(self, messages: list) -> str:
        messages.append({
            "role": "user",
            "content": (
                "You have reached the maximum investigation rounds. "
                "Please provide your final root cause analysis report "
                "based on all evidence gathered so far."
            ),
        })
        resp = self.client.chat.completions.create(
            model=self.model, messages=messages
        )
        return resp.choices[0].message.content or ""
