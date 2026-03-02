"""
Skill Registry: manages loaded skills and provides lookup.
"""

from pathlib import Path
from .skill_loader import Skill, SkillLoader


class SkillRegistry:
    """Central registry that holds all available skills."""

    def __init__(self):
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill):
        self._skills[skill.name] = skill

    def unregister(self, name: str):
        self._skills.pop(name, None)

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def list_skills(self) -> list[Skill]:
        return list(self._skills.values())

    def to_openai_tools(self) -> list[dict]:
        return [s.to_openai_tool() for s in self._skills.values()]

    def load_directory(self, skills_root: str | Path):
        for skill in SkillLoader.load_all(skills_root):
            self.register(skill)
            print(f"  [Skill] Loaded: {skill.name}")

    def __len__(self):
        return len(self._skills)

    def __contains__(self, name: str):
        return name in self._skills

    def __repr__(self):
        names = ", ".join(self._skills)
        return f"SkillRegistry([{names}])"
