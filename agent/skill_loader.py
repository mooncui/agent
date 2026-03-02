"""
Skill Loader: parses SKILL.md files into structured Skill objects.

SKILL.md format:
---
name: skill-name
description: What this skill does and when to use it
parameters:
  param1:
    type: string
    description: ...
    required: true
handler: handler.py
---
# Skill Title
(Markdown body with instructions, examples, etc.)
"""

import importlib.util
import sys
from pathlib import Path
from typing import Any

import yaml


class Skill:
    """A loaded skill with metadata, instructions, and executable handler."""

    def __init__(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        instructions: str,
        handler_fn: Any | None = None,
        skill_dir: Path | None = None,
    ):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.instructions = instructions
        self.handler_fn = handler_fn
        self.skill_dir = skill_dir

    def execute(self, **kwargs) -> str:
        if self.handler_fn is None:
            raise RuntimeError(f"Skill '{self.name}' has no handler function.")
        return self.handler_fn(**kwargs)

    def to_openai_tool(self) -> dict:
        """Convert to OpenAI function-calling tool schema."""
        properties = {}
        required = []
        for pname, pdef in self.parameters.items():
            prop = {
                "type": pdef.get("type", "string"),
                "description": pdef.get("description", ""),
            }
            if "enum" in pdef:
                prop["enum"] = pdef["enum"]
            if "default" in pdef:
                prop["default"] = pdef["default"]
            properties[pname] = prop
            if pdef.get("required", False):
                required.append(pname)

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        }

    def __repr__(self):
        return f"Skill(name={self.name!r}, params={list(self.parameters)})"


class SkillLoader:
    """Loads skills from directories containing SKILL.md files."""

    @staticmethod
    def load_from_dir(skill_dir: str | Path) -> Skill:
        skill_dir = Path(skill_dir)
        md_path = skill_dir / "SKILL.md"
        if not md_path.exists():
            raise FileNotFoundError(f"No SKILL.md found in {skill_dir}")

        text = md_path.read_text(encoding="utf-8")
        meta, body = SkillLoader._parse_frontmatter(text)

        name = meta.get("name", skill_dir.name)
        description = meta.get("description", "")
        parameters = meta.get("parameters", {})
        handler_file = meta.get("handler", "handler.py")

        handler_fn = None
        handler_path = skill_dir / handler_file
        if handler_path.exists():
            handler_fn = SkillLoader._load_handler(handler_path, name)

        return Skill(
            name=name,
            description=description,
            parameters=parameters,
            instructions=body,
            handler_fn=handler_fn,
            skill_dir=skill_dir,
        )

    @staticmethod
    def load_all(skills_root: str | Path) -> list[Skill]:
        skills_root = Path(skills_root)
        skills = []
        for sub in sorted(skills_root.iterdir()):
            if sub.is_dir() and (sub / "SKILL.md").exists():
                try:
                    skills.append(SkillLoader.load_from_dir(sub))
                except Exception as e:
                    print(f"[WARN] Failed to load skill from {sub}: {e}")
        return skills

    @staticmethod
    def _parse_frontmatter(text: str) -> tuple[dict, str]:
        if not text.startswith("---"):
            return {}, text
        parts = text.split("---", 2)
        if len(parts) < 3:
            return {}, text
        meta = yaml.safe_load(parts[1]) or {}
        body = parts[2].strip()
        return meta, body

    @staticmethod
    def _load_handler(handler_path: Path, skill_name: str):
        module_name = f"skill_handler_{skill_name.replace('-', '_')}"
        spec = importlib.util.spec_from_file_location(module_name, handler_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        if not hasattr(module, "execute"):
            raise AttributeError(
                f"handler.py in '{skill_name}' must define an execute(**kwargs) function"
            )
        return module.execute
