from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import BudgetError, ConfigurationError, PolicyError
from .models import Skill, SkillSelection, Task
from .registry import SkillRegistry


class PolicyEngine:
    """Leadership-authored role grants and invocation limits."""

    def __init__(self, path: str | Path, registry: SkillRegistry):
        self.path = Path(path).resolve()
        self.registry = registry
        try:
            self.config: dict[str, Any] = json.loads(self.path.read_text(encoding="utf-8"))
            self.global_policy = self.config["policy"]
            self.roles = self.config["roles"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ConfigurationError(f"Cannot load role policy {self.path}: {exc}") from exc

    def select(self, task: Task, workspace: str | Path | None = None) -> SkillSelection:
        try:
            role_policy = self.roles[task.role]
        except KeyError as exc:
            raise PolicyError(f"Role '{task.role}' has no policy entry") from exc
        requested = list(dict.fromkeys(task.requested_skills))
        if not requested:
            defaults = role_policy.get("defaults", {})
            requested = list(dict.fromkeys(defaults[item] for item in task.capabilities if item in defaults))
        if len(requested) > int(role_policy.get("max_skills", self.global_policy["default_max_skills_per_task"])):
            raise BudgetError(f"Role '{task.role}' may use at most {role_policy.get('max_skills')} skills per task")
        if len(requested) > int(self.global_policy["default_max_skills_per_task"]):
            raise BudgetError(f"Policy allows at most {self.global_policy['default_max_skills_per_task']} skills per task")

        allowed = set(role_policy.get("allowed", []))
        grants = set(task.approval_grants)
        skills: list[Skill] = []
        for skill_id in requested:
            skill = self.registry.get(skill_id)
            if skill.status != "active":
                raise PolicyError(f"Skill '{skill_id}' is not active (status: {skill.status})")
            if skill_id not in allowed and skill_id not in grants:
                approval_required = self.global_policy.get("require_approval_for_unregistered_skills", True)
                detail = "requires an explicit leadership approval grant" if approval_required else "is not allowed"
                raise PolicyError(f"Role '{task.role}' cannot invoke '{skill_id}': {detail}")
            skills.append(skill)

        resolved = self.registry.resolve_dependencies(tuple(item.id for item in skills))
        if len(resolved) > int(role_policy.get("max_skills", self.global_policy["default_max_skills_per_task"])):
            raise BudgetError(f"Selected skills and dependencies exceed role '{task.role}' limit")
        if len(resolved) > int(self.global_policy["default_max_skills_per_task"]):
            raise BudgetError(f"Selected skills and dependencies exceed the global skill limit")
        for skill in resolved:
            if skill.status != "active":
                raise PolicyError(f"Dependency '{skill.id}' is not active (status: {skill.status})")
            if skill.id not in allowed and skill.id not in grants:
                raise PolicyError(f"Role '{task.role}' cannot invoke dependency '{skill.id}' without an approval grant")
        max_specialists = int(self.global_policy.get("max_specialist_skills", 1))
        specialists = [skill for skill in resolved if skill.tags and "specialist" in skill.tags]
        if len(specialists) > max_specialists:
            raise PolicyError(f"Policy allows at most {max_specialists} specialist skill(s) per task")
        if self.global_policy.get("prohibit_duplicate_capabilities", True):
            capabilities = [skill.capability for skill in resolved]
            duplicates = sorted({item for item in capabilities if capabilities.count(item) > 1})
            if duplicates:
                raise PolicyError(f"Selected skills duplicate capabilities: {', '.join(duplicates)}")

        effective_budget = task.token_budget or int(role_policy.get("token_budget", self.global_policy["default_token_budget"]))
        if effective_budget > int(role_policy.get("max_token_budget", self.global_policy["max_token_budget"])):
            raise BudgetError(f"Requested token budget exceeds role '{task.role}' limit")
        if effective_budget > int(self.global_policy["max_token_budget"]):
            raise BudgetError("Requested token budget exceeds the global limit")
        estimated = sum(self.registry.estimate_instruction_tokens(skill, workspace) for skill in resolved)
        reasons = tuple(f"{skill.id}: {'requested' if skill.id in task.requested_skills else 'role default/dependency'}" for skill in resolved)
        if estimated > effective_budget:
            raise BudgetError(f"Selected skill context estimate ({estimated} tokens) exceeds task budget ({effective_budget})")
        return SkillSelection(tuple(skill.id for skill in resolved), estimated, reasons)

    def validate_task(self, task: Task) -> None:
        self.select(task)
