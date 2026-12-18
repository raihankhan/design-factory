from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .errors import FactoryError
from .evaluation import evaluate_policy, evaluate_task
from .models import Task
from .orchestrator import SkillOrchestrator
from .policy import PolicyEngine
from .registry import SkillRegistry
from .runtimes import dump_packet, get_adapter, invoke_runtime
from .workflow import Workflow

DEFAULTS = Path(__file__).resolve().parent / "defaults"


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--registry", type=Path, help="skill catalog JSON; defaults to .design-factory/skills.json or the bundled catalog")
    parser.add_argument("--policy", type=Path, help="role policy JSON; defaults to .design-factory/policy.json or the bundled policy")


def _services(args: argparse.Namespace) -> tuple[SkillRegistry, PolicyEngine, SkillOrchestrator]:
    workspace = Path(getattr(args, "cwd", None) or Path.cwd()).resolve()
    registry_path = args.registry or _project_config(workspace, "skills.json", DEFAULTS / "config/skills.json")
    policy_path = args.policy or _project_config(workspace, "policy.json", DEFAULTS / "config/policy.json")
    registry = SkillRegistry(registry_path)
    policy = PolicyEngine(policy_path, registry)
    return registry, policy, SkillOrchestrator(registry, policy)


def _project_config(workspace: Path, name: str, fallback: Path) -> Path:
    candidate = workspace / ".design-factory" / name
    return candidate if candidate.is_file() else fallback


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="design-factory", description="Governed design workflow orchestration")
    root.add_argument("--version", action="version", version=f"design-factory {__version__}")
    commands = root.add_subparsers(dest="command", required=True)

    initialize = commands.add_parser("init", help="add editable Design Factory config to the current repository")
    initialize.add_argument("--path", type=Path, default=Path.cwd(), help="repository to initialize")

    skill_install = commands.add_parser("install-skill", help="install the Design Factory entry skill for an agent runtime")
    skill_install.add_argument("--runtime", choices=("claude-code", "codex", "puku-cli"), required=True)
    skill_install.add_argument("--scope", choices=("project", "user"), default="project")
    skill_install.add_argument("--path", type=Path, default=Path.cwd(), help="project root when --scope project")
    skill_install.add_argument("--force", action="store_true", help="replace an existing skill file")

    # Keep the original Claude-only command available for existing instructions.
    claude_install = commands.add_parser("install-claude-skill", help="legacy alias for Claude Code skill installation")
    claude_install.add_argument("--scope", choices=("project", "user"), default="project")
    claude_install.add_argument("--path", type=Path, default=Path.cwd(), help="project root when --scope project")
    claude_install.add_argument("--force", action="store_true", help="replace an existing skill file")

    listing = commands.add_parser("skills", help="list registered skills without loading their instructions")
    _common(listing)
    listing.add_argument("--all", action="store_true", help="include inactive and unverified catalog entries")

    plan = commands.add_parser("plan", help="prepare a policy-checked task packet")
    _common(plan)
    plan.add_argument("task", type=Path, help="task JSON file")
    plan.add_argument("--runtime", choices=("claude-code", "codex", "puku-cli"), default="codex")
    plan.add_argument("--output", type=Path, help="write packet to a file; stdout by default")

    workflow = commands.add_parser("workflow", help="prepare a staged workflow plan")
    _common(workflow)
    workflow.add_argument("workflow", type=Path, nargs="?", help="workflow JSON; defaults to the repository's new-product workflow")
    workflow.add_argument("--brief", required=True)
    workflow.add_argument("--runtime", choices=("claude-code", "codex", "puku-cli", "custom"), default="codex")
    workflow.add_argument("--token-budget", type=int)
    workflow.add_argument("--completed", action="append", default=[], metavar="STAGE", help="mark a finished stage; repeat as needed")
    workflow.add_argument("--approved", action="append", default=[], metavar="STAGE", help="approve a completed approval-gated stage; repeat as needed")
    workflow.add_argument("--artifacts-root", type=Path, help="directory containing completed stage outputs; defaults to target repository")
    workflow.add_argument("--execute", action="store_true", help="run ready stages and persist workflow state")
    workflow.add_argument("--approve", action="append", default=[], metavar="STAGE", help="approve a completed human approval gate")
    workflow.add_argument("--permission-mode", choices=("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"), default="default")
    workflow.add_argument("--runtime-command", help="custom runtime command (when --runtime custom)")
    workflow.add_argument("--cwd", type=Path, default=Path.cwd(), help="target repository")
    workflow.add_argument("--output", type=Path)

    run = commands.add_parser("run", help="execute a policy-checked task in a coding agent CLI")
    _common(run)
    run.add_argument("task", type=Path, help="task JSON file")
    run.add_argument("--runtime", choices=("claude-code", "codex", "puku-cli", "custom"), default="codex")
    run.add_argument("--runtime-command", help="custom executable/arguments; use {prompt}, {workspace}, {output} or accept '-' on stdin")
    run.add_argument("--cwd", type=Path, default=Path.cwd(), help="target repository (defaults to the current directory)")
    run.add_argument("--permission-mode", choices=("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"), default="default", help="Claude Code permission mode; Codex uses workspace-write with on-request approvals")
    run.add_argument("--run-dir", type=Path, help="where to save traces and final response")

    evaluate = commands.add_parser("evaluate", help="run deterministic policy checks")
    _common(evaluate)
    evaluate.add_argument("--task", type=Path, help="also evaluate a task JSON")
    evaluate.add_argument("--artifacts-root", type=Path)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "init":
            target = args.path.resolve() / ".design-factory"
            files = {
                DEFAULTS / "config/skills.json": target / "skills.json",
                DEFAULTS / "config/policy.json": target / "policy.json",
                DEFAULTS / "workflows/new-product.json": target / "workflows/new-product.json",
                DEFAULTS / "examples/task.json": target / "example-task.json",
                DEFAULTS / "claude/skills/design-factory/SKILL.md": args.path.resolve() / ".claude/skills/design-factory/SKILL.md",
                DEFAULTS / "agents/skills/design-factory/SKILL.md": args.path.resolve() / ".agents/skills/design-factory/SKILL.md",
                DEFAULTS / "puku/skills/design-factory/SKILL.md": args.path.resolve() / ".puku-cli/skills/design-factory/SKILL.md",
            }
            for source, destination in files.items():
                if destination.exists():
                    continue
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(source.read_bytes())
            ignore_file = target / ".gitignore"
            if not ignore_file.exists():
                ignore_file.write_text("runs/\nworkflows/*/runs/\n", encoding="utf-8")
            sys.stdout.write(f"Initialized {target}\n")
            return 0
        if args.command in ("install-skill", "install-claude-skill"):
            runtime = args.runtime if args.command == "install-skill" else "claude-code"
            runtime_dir, skill_dir = {"claude-code": ("claude", ".claude"), "codex": ("agents", ".agents"), "puku-cli": ("puku", ".puku-cli")}[runtime]
            project_root = args.path.resolve() if args.scope == "project" else Path.home()
            destination = project_root / skill_dir / "skills/design-factory/SKILL.md"
            if destination.exists() and not args.force:
                raise ValueError(f"Skill already exists at {destination}; pass --force to replace it")
            destination.parent.mkdir(parents=True, exist_ok=True)
            source = DEFAULTS / runtime_dir / "skills/design-factory/SKILL.md"
            destination.write_bytes(source.read_bytes())
            invocation = "$design-factory" if runtime == "codex" else "/design-factory"
            runtime_name = {"claude-code": "Claude Code", "codex": "Codex", "puku-cli": "Puku CLI"}[runtime]
            sys.stdout.write(f"Installed {invocation} at {destination}\nStart or restart {runtime_name} to discover it.\n")
            return 0
        registry, policy, orchestrator = _services(args)
        if args.command == "skills":
            rows = [{"id": item.id, "name": item.name, "capability": item.capability, "license": item.license, "version": item.version, "status": item.status, "repository": item.repository, "context_tokens": item.context_tokens, "verification": item.verification, "install_commands": item.install_commands} for item in registry.list(include_archived=args.all)]
            output = json.dumps(rows, indent=2) + "\n"
        elif args.command == "plan":
            task = Task.from_dict(json.loads(args.task.read_text(encoding="utf-8")))
            assignment = orchestrator.prepare(task, Path.cwd())
            output = dump_packet(get_adapter(args.runtime).render(assignment))
        elif args.command == "workflow":
            workspace = args.cwd.resolve()
            workflow_path = args.workflow or _project_config(workspace, "workflows/new-product.json", DEFAULTS / "workflows/new-product.json")
            work = Workflow(workflow_path)
            if args.execute:
                if args.completed or args.approved:
                    raise ValueError("Use --approve with --execute; --completed/--approved are for planning")
                return _execute_workflow(args, work, orchestrator, workspace)
            artifact_root = args.artifacts_root or workspace
            if not artifact_root.is_absolute():
                artifact_root = workspace / artifact_root
            if not args.artifacts_root:
                artifact_root = _default_workflow_artifact_root(workspace, work, args.brief)
            stages = work.plan(orchestrator, args.brief, args.token_budget, tuple(args.completed), tuple(args.approved), artifact_root, workspace)
            adapter = get_adapter(args.runtime)
            output = json.dumps({"workflow": work.name, "runtime": args.runtime, "stages": [{**{key: value for key, value in stage.items() if key != "assignment"}, **({"packet": adapter.render(_assignment(stage["assignment"]))} if "assignment" in stage else {})} for stage in stages]}, indent=2, ensure_ascii=False) + "\n"
        elif args.command == "run":
            workspace = args.cwd.resolve()
            if not workspace.is_dir():
                raise ValueError(f"Target repository does not exist: {workspace}")
            task_path = args.task if args.task.is_absolute() else workspace / args.task
            task = Task.from_dict(json.loads(task_path.read_text(encoding="utf-8")))
            task = Task(**{**task.__dict__, "artifacts": tuple(str((workspace / item).resolve()) if not Path(item).is_absolute() else item for item in task.artifacts)})
            assignment = orchestrator.prepare(task, workspace)
            run_name = re.sub(r"[^a-zA-Z0-9_.-]+", "-", task.id).strip("-.") or "task"
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            run_dir = args.run_dir.resolve() if args.run_dir else workspace / ".design-factory" / "runs" / f"{run_name}-{stamp}"
            if run_dir.exists() and any(run_dir.iterdir()):
                raise ValueError(f"Run directory is not empty: {run_dir}")
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "assignment.json").write_text(json.dumps(assignment.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            result = invoke_runtime(args.runtime, assignment, workspace, run_dir, args.permission_mode, args.runtime_command)
            metadata = {"task_id": task.id, "role": task.role, "runtime": args.runtime, "command": list(result.command), "exit_code": result.exit_code, "trace": result.trace_path, "result": result.result_path, "selected_skills": list(assignment.skill_ids), "estimated_skill_tokens": assignment.estimated_skill_tokens, "token_budget": assignment.token_budget}
            (run_dir / "run.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            sys.stdout.write(f"\nRun artifacts: {run_dir}\n")
            return result.exit_code
        else:
            results = {"policy": evaluate_policy(policy)}
            if args.task:
                task = Task.from_dict(json.loads(args.task.read_text(encoding="utf-8")))
                results["task"] = evaluate_task(policy, task, args.artifacts_root)
            output = json.dumps(results, indent=2, ensure_ascii=False) + "\n"
            sys.stdout.write(output)
            return 0 if all(value["passed"] for value in results.values()) else 1
        output_path = getattr(args, "output", None)
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)
        return 0
    except (FactoryError, OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(f"design-factory: {exc}\n")
        return 2


def _execute_workflow(args: argparse.Namespace, work: Workflow, orchestrator: SkillOrchestrator, workspace: Path) -> int:
    if not workspace.is_dir():
        raise ValueError(f"Target repository does not exist: {workspace}")
    workflow_id = re.sub(r"[^a-zA-Z0-9_.-]+", "-", work.name).strip("-.").lower() or "workflow"
    brief_id = hashlib.sha256(args.brief.encode("utf-8")).hexdigest()[:10]
    run_id = f"{workflow_id}-{brief_id}"
    workflow_dir = workspace / ".design-factory" / "workflows" / run_id
    workflow_dir.mkdir(parents=True, exist_ok=True)
    state_path = workflow_dir / "state.json"
    signature = hashlib.sha256(work.path.read_bytes()).hexdigest()
    if state_path.is_file():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("brief") != args.brief or state.get("workflow") != work.name or state.get("workflow_signature") != signature:
            raise ValueError(f"Workflow state exists at {state_path} for a different brief or workflow definition; archive it before starting another run")
    else:
        initial_artifacts_root = args.artifacts_root or _default_workflow_artifact_root(workspace, work, args.brief)
        if not initial_artifacts_root.is_absolute():
            initial_artifacts_root = workspace / initial_artifacts_root
        state = {"workflow": work.name, "workflow_signature": signature, "brief": args.brief, "artifacts_root": str(initial_artifacts_root.resolve()), "completed": [], "approved": [], "approval_log": []}
    completed = list(state["completed"])
    approved = list(state["approved"])
    artifacts_root = args.artifacts_root or Path(state["artifacts_root"])
    if not artifacts_root.is_absolute():
        artifacts_root = workspace / artifacts_root
    artifacts_root = artifacts_root.resolve()
    if str(artifacts_root) != state["artifacts_root"]:
        raise ValueError(f"This workflow run uses artifact root {state['artifacts_root']}; use that path to resume it")
    if not artifacts_root.is_relative_to(workspace.resolve()):
        raise ValueError("Workflow artifacts must stay inside the target repository workspace")

    for stage_id in args.approve:
        if stage_id not in completed:
            raise ValueError(f"Cannot approve stage '{stage_id}' before it has completed")
        stage = next((item for item in work.stages if item.id == stage_id), None)
        if stage is None or not stage.approval_required:
            raise ValueError(f"Stage '{stage_id}' does not require approval")
        if stage_id not in approved:
            approved.append(stage_id)
            state["approval_log"].append({"stage": stage_id, "approved_at": datetime.now(timezone.utc).isoformat()})
    state["approved"] = approved
    state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    while True:
        stages = work.plan(orchestrator, args.brief, args.token_budget, tuple(completed), tuple(approved), artifacts_root, workspace)
        ready = next((item for item in stages if item["status"] == "ready"), None)
        if ready is None:
            pending = [item["stage"] for item in stages if item["status"] in ("blocked", "awaiting_approval")]
            if pending:
                sys.stdout.write(f"Workflow paused. Pending: {', '.join(pending)}\n")
            else:
                sys.stdout.write(f"Workflow complete. State: {state_path}\n")
            return 0
        stage = next(item for item in work.stages if item.id == ready["stage"])
        assignment = _assignment(ready["assignment"])
        output_path = Path(ready["output_artifact"])
        if not output_path.is_relative_to(artifacts_root.resolve()):
            raise ValueError(f"Workflow stage output escapes the artifacts root: {output_path}")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        assignment = replace(assignment, expected_output={**assignment.expected_output, "artifact": str(output_path)})
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        run_dir = workflow_dir / "runs" / stage.id / stamp
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "assignment.json").write_text(json.dumps(assignment.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        sys.stderr.write(f"Running workflow stage '{stage.id}' with {args.runtime}...\n")
        result = invoke_runtime(args.runtime, assignment, workspace, run_dir, args.permission_mode, args.runtime_command)
        metadata = {"stage": stage.id, "runtime": args.runtime, "command": list(result.command), "exit_code": result.exit_code, "trace": result.trace_path, "result": result.result_path}
        (run_dir / "run.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if result.exit_code != 0:
            return result.exit_code
        if not output_path.exists():
            sys.stderr.write(f"Stage '{stage.id}' did not create its expected artifact: {output_path}\n")
            return 1
        completed.append(stage.id)
        state["completed"] = completed
        state_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        sys.stdout.write(f"Completed stage '{stage.id}': {output_path}\n")
        if stage.approval_required and stage.id not in approved:
            sys.stdout.write(f"Human approval required. Review the artifact, then rerun with --approve {stage.id}.\nState: {state_path}\n")
            return 0


def _default_workflow_artifact_root(workspace: Path, work: Workflow, brief: str) -> Path:
    workflow_id = re.sub(r"[^a-zA-Z0-9_.-]+", "-", work.name).strip("-.").lower() or "workflow"
    brief_id = hashlib.sha256(brief.encode("utf-8")).hexdigest()[:10]
    return workspace / "artifacts" / "design-factory" / f"{workflow_id}-{brief_id}"


def _assignment(value: dict):
    from .models import Assignment
    return Assignment(**value)


if __name__ == "__main__":
    raise SystemExit(main())
