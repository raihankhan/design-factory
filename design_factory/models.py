from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    description: str
    capability: str
    source: str
    repository: str
    license: str
    version: str
    status: str = "active"
    instruction_path: str | None = None
    dependencies: tuple[str, ...] = ()
    execution_permissions: tuple[str, ...] = ()
    context_tokens: int | None = None
    benchmark: dict[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()
    verification: dict[str, Any] = field(default_factory=dict)
    install_commands: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Skill":
        data = dict(value)
        for key in ("dependencies", "execution_permissions", "tags"):
            data[key] = tuple(data.get(key, ()))
        return cls(**data)


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    description: str
    role: str
    capabilities: tuple[str, ...] = ()
    requested_skills: tuple[str, ...] = ()
    token_budget: int | None = None
    context: dict[str, Any] = field(default_factory=dict)
    artifacts: tuple[str, ...] = ()
    approval_grants: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Task":
        data = dict(value)
        for key in ("capabilities", "requested_skills", "artifacts", "approval_grants"):
            data[key] = tuple(data.get(key, ()))
        data.setdefault("id", "task")
        data.setdefault("title", data["id"])
        data.setdefault("description", "")
        data.setdefault("role", "")
        return cls(**data)


@dataclass(frozen=True)
class SkillSelection:
    skill_ids: tuple[str, ...]
    estimated_tokens: int
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class Assignment:
    task_id: str
    role: str
    title: str
    description: str
    skill_ids: tuple[str, ...]
    skill_instructions: dict[str, str]
    token_budget: int
    estimated_skill_tokens: int
    context: dict[str, Any]
    artifacts: tuple[str, ...]
    expected_output: dict[str, Any]
    missing_local_skills: dict[str, dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class WorkflowStage:
    id: str
    role: str
    title: str
    description: str
    capabilities: tuple[str, ...]
    depends_on: tuple[str, ...] = ()
    output_artifact: str = ""
    skills: tuple[str, ...] = ()
    approval_required: bool = False

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "WorkflowStage":
        data = dict(value)
        for key in ("capabilities", "depends_on", "skills"):
            data[key] = tuple(data.get(key, ()))
        return cls(**data)


def resolve_artifact_paths(paths: tuple[str, ...], base: Path) -> tuple[str, ...]:
    return tuple(str((base / path).resolve()) if not Path(path).is_absolute() else str(Path(path)) for path in paths)
