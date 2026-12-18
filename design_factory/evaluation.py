from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import Task
from .policy import PolicyEngine


def evaluate_policy(policy: PolicyEngine) -> dict[str, Any]:
    """Deterministic governance checks; no model call or skill content loading."""
    findings: list[dict[str, str]] = []
    for role, config in policy.roles.items():
        for skill_id in config.get("allowed", []):
            skill = policy.registry.skills.get(skill_id)
            if skill is None:
                findings.append({"level": "error", "role": role, "message": f"Unknown allowed skill: {skill_id}"})
            elif skill.status != "active":
                findings.append({"level": "error", "role": role, "message": f"Allowed skill is not active: {skill_id}"})
        for capability, skill_id in config.get("defaults", {}).items():
            skill = policy.registry.skills.get(skill_id)
            if skill is None or skill_id not in config.get("allowed", []):
                findings.append({"level": "error", "role": role, "message": f"Default '{capability}' must reference an allowed registered skill: {skill_id}"})
            elif skill.capability != capability:
                findings.append({"level": "warning", "role": role, "message": f"Default capability '{capability}' maps to skill capability '{skill.capability}'"})
        if config.get("max_skills", 0) > policy.global_policy.get("default_max_skills_per_task", 0):
            findings.append({"level": "warning", "role": role, "message": "Role skill limit exceeds global default and will be clamped"})
    return {"passed": not any(item["level"] == "error" for item in findings), "findings": findings}


def evaluate_task(policy: PolicyEngine, task: Task, artifact_root: Path | None = None) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    try:
        selection = policy.select(task)
        selected = list(selection.skill_ids)
        budget = task.token_budget or policy.roles[task.role].get("token_budget", policy.global_policy["default_token_budget"])
        findings.append({"level": "info", "message": f"Policy approved {len(selected)} skill(s); estimated skill context {selection.estimated_tokens}/{budget} tokens."})
    except Exception as exc:
        selected = []
        findings.append({"level": "error", "message": str(exc)})
    if artifact_root:
        for path in task.artifacts:
            resolved = Path(path) if Path(path).is_absolute() else artifact_root / path
            if not resolved.exists():
                findings.append({"level": "error", "message": f"Missing upstream artifact: {resolved}"})
    return {"passed": not any(item["level"] == "error" for item in findings), "selected_skills": selected, "findings": findings}
