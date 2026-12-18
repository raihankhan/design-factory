from __future__ import annotations

from pathlib import Path

from .models import Assignment, Task
from .policy import PolicyEngine
from .registry import SkillRegistry


class SkillOrchestrator:
    """Selects the minimum policy-approved context and creates agent packets."""

    def __init__(self, registry: SkillRegistry, policy: PolicyEngine):
        self.registry = registry
        self.policy = policy

    def prepare(self, task: Task, workspace: str | Path | None = None) -> Assignment:
        selection = self.policy.select(task, workspace)
        # Load only instructions explicitly selected by the leadership policy.
        instructions = {}
        missing_local_skills = {}
        for skill_id in selection.skill_ids:
            skill = self.registry.get(skill_id)
            instruction_file = self.registry.instruction_file(skill, workspace)
            if instruction_file is None:
                instructions[skill_id] = ""
                missing_local_skills[skill_id] = {
                    "name": skill.name,
                    "repository": skill.repository,
                    "license": skill.license,
                    "version": skill.version,
                    "configured_instruction_path": skill.instruction_path,
                    "install_commands": skill.install_commands,
                }
            else:
                instructions[skill_id] = instruction_file.read_text(encoding="utf-8")
        role = self.policy.roles[task.role]
        return Assignment(
            task_id=task.id,
            role=task.role,
            title=task.title,
            description=task.description,
            skill_ids=selection.skill_ids,
            skill_instructions=instructions,
            token_budget=task.token_budget or int(role.get("token_budget", self.policy.global_policy["default_token_budget"])),
            estimated_skill_tokens=selection.estimated_tokens,
            context=task.context,
            artifacts=task.artifacts,
            expected_output=role.get("expected_output", {"format": "markdown", "artifact": "task-output.md"}),
            missing_local_skills=missing_local_skills,
        )
