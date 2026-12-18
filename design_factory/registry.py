from __future__ import annotations

import json
from pathlib import Path

from .errors import ConfigurationError, SkillLoadError
from .models import Skill


class SkillRegistry:
    """Metadata index. Instruction files are read only for selected skills."""

    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            entries = payload["skills"]
            self.skills = {item["id"]: Skill.from_dict(item) for item in entries}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ConfigurationError(f"Cannot load skill registry {self.path}: {exc}") from exc
        if len(self.skills) != len(entries):
            raise ConfigurationError("Skill registry contains duplicate ids")

    def get(self, skill_id: str) -> Skill:
        try:
            return self.skills[skill_id]
        except KeyError as exc:
            raise ConfigurationError(f"Unknown skill '{skill_id}'") from exc

    def list(self, include_archived: bool = True) -> list[Skill]:
        result = self.skills.values()
        if not include_archived:
            result = (skill for skill in result if skill.status == "active")
        return sorted(result, key=lambda item: item.id)

    def instruction_file(self, skill: Skill, workspace: str | Path | None = None) -> Path | None:
        candidates: list[Path] = []
        if skill.instruction_path:
            declared = Path(skill.instruction_path).expanduser()
            candidates.append(declared if declared.is_absolute() else self.path.parent / declared)
        if workspace:
            root = Path(workspace).resolve()
            candidates.extend(root / base / skill.id / "SKILL.md" for base in (".agents/skills", ".claude/skills", ".codex/skills", ".puku-cli/skills"))
        candidates.extend(Path.home() / base / skill.id / "SKILL.md" for base in (".agents/skills", ".claude/skills", ".codex/skills", ".puku-cli/skills"))
        for candidate in candidates:
            if candidate.is_file():
                return candidate.resolve()
        return None

    def load_instructions(self, skill: Skill, workspace: str | Path | None = None) -> str:
        candidate = self.instruction_file(skill, workspace)
        if candidate is None:
            return ""
        try:
            return candidate.read_text(encoding="utf-8")
        except OSError as exc:
            raise SkillLoadError(f"Cannot read instructions for '{skill.id}' at {candidate}: {exc}") from exc

    def estimate_instruction_tokens(self, skill: Skill, workspace: str | Path | None = None) -> int:
        if not self.instruction_file(skill, workspace):
            return skill.context_tokens or 0
        # Read only the already-selected skill; unselected libraries stay untouched.
        return max(skill.context_tokens or 0, (len(self.load_instructions(skill, workspace)) + 3) // 4)

    def resolve_dependencies(self, skill_ids: tuple[str, ...] | list[str]) -> list[Skill]:
        ordered: list[Skill] = []
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(skill_id: str) -> None:
            if skill_id in visiting:
                raise ConfigurationError(f"Skill dependency cycle detected at '{skill_id}'")
            if skill_id in visited:
                return
            skill = self.get(skill_id)
            visiting.add(skill_id)
            for dependency in skill.dependencies:
                visit(dependency)
            visiting.remove(skill_id)
            visited.add(skill_id)
            ordered.append(skill)

        for item in skill_ids:
            visit(item)
        return ordered
