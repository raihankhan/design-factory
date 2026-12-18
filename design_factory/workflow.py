from __future__ import annotations

import json
from pathlib import Path

from .errors import ConfigurationError
from .models import Task, WorkflowStage
from .orchestrator import SkillOrchestrator


class Workflow:
    def __init__(self, path: str | Path):
        self.path = Path(path).resolve()
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            self.name = payload["name"]
            self.stages = [WorkflowStage.from_dict(item) for item in payload["stages"]]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ConfigurationError(f"Cannot load workflow {self.path}: {exc}") from exc
        ids = {stage.id for stage in self.stages}
        if len(ids) != len(self.stages):
            raise ConfigurationError("Workflow contains duplicate stage ids")
        for stage in self.stages:
            missing = set(stage.depends_on) - ids
            if missing:
                raise ConfigurationError(f"Stage '{stage.id}' depends on unknown stages: {', '.join(sorted(missing))}")
        self._topological_order()

    def _topological_order(self) -> list[WorkflowStage]:
        remaining = {stage.id: stage for stage in self.stages}
        completed: set[str] = set()
        ordered: list[WorkflowStage] = []
        while remaining:
            ready = [stage for stage in remaining.values() if set(stage.depends_on) <= completed]
            if not ready:
                raise ConfigurationError("Workflow dependency cycle detected")
            for stage in ready:
                ordered.append(stage)
                completed.add(stage.id)
                del remaining[stage.id]
        return ordered

    def plan(
        self,
        orchestrator: SkillOrchestrator,
        brief: str,
        token_budget: int | None = None,
        completed: tuple[str, ...] = (),
        approved: tuple[str, ...] = (),
        artifact_root: Path | None = None,
        workspace: Path | None = None,
    ) -> list[dict]:
        packets = []
        ids = {stage.id for stage in self.stages}
        unknown = (set(completed) | set(approved)) - ids
        if unknown:
            raise ConfigurationError(f"Unknown completed/approved workflow stages: {', '.join(sorted(unknown))}")
        completed_set = set(completed)
        approved_set = set(approved)
        stages_by_id = {stage.id: stage for stage in self.stages}
        invalid_approvals = {item for item in approved_set if item not in completed_set or not stages_by_id[item].approval_required}
        if invalid_approvals:
            raise ConfigurationError("Only completed approval-required stages can be marked approved: " + ", ".join(sorted(invalid_approvals)))
        for stage_id in completed_set:
            stage = stages_by_id[stage_id]
            unmet = set(stage.depends_on) - completed_set
            if unmet:
                raise ConfigurationError(f"Stage '{stage_id}' cannot be complete before: {', '.join(sorted(unmet))}")
            unapproved = {item for item in stage.depends_on if stages_by_id[item].approval_required and item not in approved_set}
            if unapproved:
                raise ConfigurationError(f"Stage '{stage_id}' cannot be complete before approval of: {', '.join(sorted(unapproved))}")
            root = artifact_root or Path.cwd()
            output = Path(stage.output_artifact)
            output = output if output.is_absolute() else root / output
            if not output.exists():
                raise ConfigurationError(f"Stage '{stage_id}' output artifact does not exist: {output}")
        root = (artifact_root or Path.cwd()).resolve()
        output_by_stage = {}
        for stage in self.stages:
            output = Path(stage.output_artifact)
            output_by_stage[stage.id] = str((output if output.is_absolute() else root / output).resolve())
        for stage in self._topological_order():
            if stage.id in completed_set:
                status = "awaiting_approval" if stage.approval_required and stage.id not in approved_set else "completed"
            else:
                ready = set(stage.depends_on) <= completed_set and all(
                    not stages_by_id[item].approval_required or item in approved_set for item in stage.depends_on
                )
                status = "ready" if ready else "blocked"
            item = {
                "stage": stage.id,
                "status": status,
                "depends_on": list(stage.depends_on),
                "output_artifact": stage.output_artifact,
                "approval_required": stage.approval_required,
            }
            if status != "ready":
                packets.append(item)
                continue
            task = Task(
                id=stage.id,
                title=stage.title,
                description=stage.description,
                role=stage.role,
                capabilities=stage.capabilities,
                requested_skills=stage.skills,
                token_budget=token_budget,
                context={"brief": brief, "upstream_artifacts": [output_by_stage[item] for item in stage.depends_on]},
                artifacts=tuple(output_by_stage[item] for item in stage.depends_on),
            )
            assignment = orchestrator.prepare(task, workspace)
            item["assignment"] = assignment.to_dict()
            packets.append(item)
        return packets
