# Design Factory

The [Next.js website](web/) introduces the workflow and team with an illustrated, scroll-driven hero. It uses Tailwind CSS. Run `cd web && npm ci && npm run dev` and open `http://localhost:3000`. See [RELEASING.md](RELEASING.md) for the GitHub Pages workflow and version tags.

**A governed design team for your coding agent.** Route product and UI work through a small set of specialist roles, a leadership-controlled skill policy, and workflows that carry forward artifacts instead of entire conversations.

Invoke it where you already work: `/design-factory` in Claude Code, `$design-factory` in Codex, or the `design-factory` CLI. The same registry, role policy, token budgets, and workflow rules apply across runtimes.

> **Lean by design:** one orchestrator, six logical design roles, and only the policy-approved skills for each task. No preloaded skill library and no extra agent sessions required for slash-command work.

## Architecture

The control plane is runtime-independent. Entry points send a brief to the orchestrator; leadership-owned registry and policy decide which role may use which skills. Runtime adapters hand the approved assignment to the current session or a selected agent CLI. Workflows connect stages through named artifacts and human approval gates.

```mermaid
flowchart LR
    request([Product brief<br/>or design task]) --> entry[Entry points<br/>Claude Code · Codex · CLI]

    subgraph control[Governed control plane]
        registry[(Skill registry)]
        policy[(Role and skill policy)]
        orchestrator[Skill orchestrator<br/>role · capability · budget]
        registry --> orchestrator
        policy --> orchestrator
    end

    entry --> orchestrator
    orchestrator --> adapter[Runtime packet adapters<br/>Claude · Codex · custom]
    adapter --> agent[Current agent session<br/>or selected CLI runtime]
    agent --> artifacts[(Artifacts · workflow state · traces)]
    workflow[Workflow runner<br/>dependencies · approval gates] --> orchestrator
    workflow --> artifacts

    classDef surface fill:#f6f8fa,stroke:#8c959f,color:#1f2328,stroke-width:1px;
    classDef controlNode fill:#ddf4ff,stroke:#54aeff,color:#0a3069,stroke-width:1px;
    classDef focal fill:#0969da,stroke:#0550ae,color:#ffffff,stroke-width:2px;
    classDef artifact fill:#dafbe1,stroke:#4ac26b,color:#116329,stroke-width:1px;
    class request,entry,adapter,agent,workflow surface;
    class registry,policy controlNode;
    class orchestrator focal;
    class artifacts artifact;
```

## Design team hierarchy

The factory has **six logical design roles**, organized under leadership governance. The leadership council owns the operating rules; the Design Director sets task scope and delegation; the Skill Orchestrator enforces those decisions. Five specialist roles do the design and engineering work. The council and orchestrator are not extra model sessions, and the Director is invoked only when planning or delegation needs separate attention.

```mermaid
flowchart TD
    council[Design Leadership Council<br/>scope · quality bar · approvals]
    director[Design Director<br/>brief · delegate · decision gates]
    governance[(Skill registry + role policy<br/>catalog · grants · budgets)]
    orchestrator[Skill Orchestrator<br/>authorize · budget · packet]

    council -->|direction and delegation| director
    council -->|owns and updates| governance
    director -->|role + capability assignment| orchestrator
    governance -->|approved skill defaults| orchestrator

    orchestrator -->|UX assignment| ux[Product UX Designer<br/>journeys · information architecture]
    orchestrator -->|visual assignment| creative[Creative Designer<br/>art direction · composition]
    orchestrator -->|system assignment| systems[Design Systems Engineer<br/>tokens · component contracts]
    orchestrator -->|build assignment| engineer[Design Engineer<br/>frontend · interactions]
    orchestrator -->|review assignment| qa[Design QA & Critic<br/>accessibility · evidence · findings]

    classDef leadership fill:#f6f8fa,stroke:#8c959f,color:#1f2328;
    classDef policy fill:#fff8c5,stroke:#d4a72c,color:#4d2d00;
    classDef control fill:#0969da,stroke:#0550ae,color:#ffffff,stroke-width:2px;
    classDef specialist fill:#ddf4ff,stroke:#54aeff,color:#0a3069;
    class council,director leadership;
    class governance policy;
    class orchestrator control;
    class ux,creative,systems,engineer,qa specialist;
```

### Who owns what

| Layer / role | Responsibility | Delegation or output |
|---|---|---|
| **Design Leadership Council** | Sets product-design scope, quality principles, approved skills, role grants, token limits, and approval rules. | Maintains the bundled catalog and policy, or `.design-factory/skills.json` and `.design-factory/policy.json` for repository-specific governance; it is not an always-on agent. |
| **Design Director** | Turns a broad brief into a bounded assignment, chooses the role and capability, sets acceptance criteria, and identifies decision gates. | Sends one focused assignment to the orchestrator, or uses the staged workflow when work needs multiple specialties. It does not run by default for every task. |
| **Skill Orchestrator** | Applies policy, resolves approved skill defaults and dependencies, checks budgets, then loads only the selected instructions. | Produces a role-specific runtime packet with the brief, approved skills, budget, artifact references, and expected output. It enforces policy; it does not make creative decisions. |
| **Product UX Designer** | User needs, journeys, navigation, information architecture, states, and acceptance criteria. | Produces the UX specification for creative direction and later stages. |
| **Creative Designer** | Visual principles, art direction, composition, and screen-level direction. | Produces visual direction; the workflow pauses here for human approval. |
| **Design Systems Engineer** | Design tokens, reusable components, and consistency rules. | Produces system guidance from approved UX and visual direction. |
| **Design Engineer** | Implements the approved interface and interaction behavior in the target repository. | Produces the working UI for independent review. |
| **Design QA & Critic** | Checks the result against requirements, responsiveness, accessibility, and supplied evidence. | Produces actionable findings using the brief and upstream artifacts, not the full conversation. |

### Delegation in practice

1. **Leadership defines the boundaries.** The catalog lists available skills and metadata. The role policy grants skills to roles, maps capabilities to defaults, and sets approval and token limits.
2. **The Director narrows the assignment.** A focused request goes to one role and capability. A new product request can use the dependency-aware workflow instead of loading every specialist for every task.
3. **The Orchestrator checks and packages it.** It rejects unknown, inactive, unauthorized, duplicate-capability, or over-budget skill selections; resolves permitted dependencies; lazily reads only selected skill instructions; and builds the Claude, Codex, or custom packet.
4. **Specialists work from artifacts.** Each stage receives a compact brief and named upstream outputs. The workflow advances only after dependencies exist. Visual direction requires human approval before the system and implementation stages proceed.
5. **QA reviews independently.** The critic receives acceptance criteria and UX, direction, system, and implementation artifacts, then reports concrete gaps for follow-up.

The six roles are a **logical team**, not six required LLM calls. Slash-command work stays in the current Claude Code, Codex, or Puku CLI session. The CLI workflow can dispatch stage-specific runtime sessions when you explicitly run it in execute mode.

### From request to governed work

Each focused task is routed to one role and capability. The policy engine checks role access, approval grants, dependencies, duplicate capabilities, and context budgets before the orchestrator loads selected skill instructions. A policy or budget failure stops before dispatch.

```mermaid
flowchart TD
    request([Design request]) --> route[Route to one role<br/>and capability]
    route --> check{Role access<br/>and budgets pass?}
    check -- No --> blocked[Stop with policy<br/>or budget error]
    check -- Yes --> select[Select role defaults<br/>and approved dependencies]
    select --> load[Load only selected<br/>skill instructions]
    load --> packet[Build Claude or Codex<br/>assignment packet]
    packet --> execute[Execute in current session<br/>or selected CLI runtime]
    execute --> save[(Save output, trace<br/>and workflow state)]

    classDef start fill:#f6f8fa,stroke:#8c959f,color:#1f2328;
    classDef decision fill:#fff8c5,stroke:#d4a72c,color:#4d2d00;
    classDef step fill:#ddf4ff,stroke:#54aeff,color:#0a3069;
    classDef error fill:#ffebe9,stroke:#ff8182,color:#82071e;
    classDef artifactNode fill:#dafbe1,stroke:#4ac26b,color:#116329;
    class request start;
    class check decision;
    class route,select,load,packet,execute step;
    class blocked error;
    class save artifactNode;
```

### Staged product workflow

For larger product work, the workflow runner orders specialist assignments by dependency. The visual direction stage pauses for human approval before design-system and implementation work continues; QA receives the resulting artifacts for an independent review.

```mermaid
flowchart LR
    brief([Product brief]) --> ux[Product UX<br/>journeys · IA · states]
    ux --> direction[Creative direction<br/>visual principles]
    direction --> approval{Human approval}
    approval -- Approved --> system[Design system<br/>tokens · components]
    system --> build[Design engineer<br/>implementation]
    build --> qa[Design QA<br/>review · findings]
    ux -. upstream artifact .-> qa
    direction -. upstream artifact .-> qa
    system -. upstream artifact .-> qa

    classDef input fill:#f6f8fa,stroke:#8c959f,color:#1f2328;
    classDef stage fill:#ddf4ff,stroke:#54aeff,color:#0a3069;
    classDef gate fill:#fff8c5,stroke:#d4a72c,color:#4d2d00,stroke-width:2px;
    classDef final fill:#dafbe1,stroke:#4ac26b,color:#116329;
    class brief input;
    class ux,direction,system,build stage;
    class approval gate;
    class qa final;
```

## What is included

- A skill registry with source, version, license, capability, dependencies, execution permissions, context estimate, benchmark metadata, and lifecycle status.
- A leadership-managed role-to-skill policy with allow lists, defaults, approval grants, duplicate-capability rules, specialist limits, and token budgets.
- A lazy skill loader. Only selected skills' instruction files are read. Instructions can be supplied by absolute path or a path relative to the registry file. Skills installed in the target runtime can instead be referenced by ID without copying their instructions here.
- Claude Code, Codex, and Puku CLI JSON packet adapters that carry only the assigned context, skills, artifact inputs, and expected output.
- A dependency-aware workflow runner that persists state, passes explicit artifact paths, and stops for human approval at decision gates.
- Deterministic policy and task evaluation without an LLM call.

The first workflow uses six logical roles, not six required model sessions: design director, product UX designer, creative designer, design systems engineer, design engineer, and design QA. The director is represented as a policy role and decision gate; it does not need to run on every task.

## Quick start

Requires Python 3.11 or newer and at least one coding-agent CLI. The factory package uses only the Python standard library.

### 1. Install a coding-agent runtime

**Claude Code** — use Anthropic's native installer on macOS, Linux, or WSL:

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

On Windows PowerShell:

```powershell
irm https://claude.ai/install.ps1 | iex
```

See [Claude Code setup](https://code.claude.com/docs/en/setup) for platform-specific requirements and alternatives.

**Codex CLI** — use the native installer on macOS or Linux:

```sh
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

On Windows PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```

Package-manager alternatives are `npm install -g @openai/codex` or `brew install --cask codex`. See the [Codex CLI installation guide](https://github.com/openai/codex#quickstart) for current options. Confirm the CLI is available with `claude --version` or `codex --version`.

**Puku CLI** — see the [Puku installation guide](https://puku.sh/docs/puku-cli/installation):

```sh
curl -fsSL https://puku-cli.pkgs.puku.sh/install.sh | bash
puku-cli --version
```

### 2. Install the factory CLI

Install the factory once so its command is available from any repository:

```sh
cd /path/to/design-factory
python3 -m pip install --user .
```

Or install it from GitHub into an isolated tool environment:

```sh
pipx install git+https://github.com/raihankhan/design-factory.git
```

The agent plugin supplies the entry skill; the Python CLI must also be on `PATH` for policy planning.

### 3. Install Design Factory for your agent

Choose the marketplace commands for your runtime. All three plugins use the same `skills/design-factory/` entry point:

```sh
# Claude Code
claude plugin marketplace add raihankhan/design-factory
claude plugin install design-factory@design-factory

# Codex
codex plugin marketplace add raihankhan/design-factory
codex plugin add design-factory@design-factory

# Puku CLI
puku-cli plugin marketplace add raihankhan/design-factory
puku-cli plugin install design-factory@design-factory
```

Restart the agent after installation. Plugin skills may be namespaced: in Claude Code, select `/design-factory:design-factory`; in Puku CLI, use `/skills` to select the installed skill; in Codex, select Design Factory from the skill picker. To install from a local checkout, replace `raihankhan/design-factory` in the marketplace command with the checkout path.

Alternatively, install an unnamespaced entry skill directly for Claude Code or Codex:

```sh
design-factory install-skill --runtime claude-code --scope user
design-factory install-skill --runtime codex --scope user
design-factory install-skill --runtime puku-cli --scope user
```

With this direct installation, invoke `/design-factory Build a polished billing dashboard for finance admins` in Claude Code or Puku CLI, or `$design-factory Build a polished billing dashboard for finance admins` in Codex. Use `--scope project` to install only for the current repository.

In each target repository, initialize editable local policy and workflow files:

```sh
cd /path/to/your/repository
design-factory init
design-factory skills
design-factory evaluate
```

`init` creates `.design-factory/skills.json`, `.design-factory/policy.json`, the default workflow, an example task, and project-scoped entry skills for Claude Code, Codex, and Puku CLI. The local catalog and policy override the bundled defaults. Edit these files to control that repository's skill use. Without `init`, the slash skill uses bundled policy automatically and does not change the project's configuration.

With the direct Claude Code installation, open the repository and invoke the factory:

```text
/design-factory Build a polished billing dashboard for finance admins
```

The entry skill asks the CLI to plan the assignment under the repo's role and skill policy, then the current agent session performs the work. Claude Code, Codex, and Puku CLI use the same policy. Focused requests use one role; use the staged workflow below when you want the complete UX-to-QA process.

Install just the skills the default policy selects into the current repository. These commands install project-local copies for both runtimes:

The catalog is intentionally broader than the active defaults. It currently records **23 skill entries**: six active, policy-eligible skills; nine verified candidates awaiting leadership activation and version pinning; and eight unverified candidates. Registration does not install or invoke a skill. If a selected skill is missing from local skill directories and unavailable in the runtime, the role pauses and asks before installing it. The leadership policy still limits each task to at most two skills and one specialist.

| Role | Default skill | Other policy-approved option |
|---|---|---|
| Product UX Designer | [Information Architecture](https://github.com/Owl-Listener/designer-skills) | [Apple Design Skill](https://github.com/dickwu/apple-design-skill) |
| Creative Designer | [Taste Skill](https://github.com/Leonxlnx/taste-skill) | Hallmark; Apple Design Skill |
| Design Systems Engineer | [Impeccable](https://github.com/pbakaus/impeccable) | — |
| Design Engineer | [Anthropic Frontend Design](https://github.com/anthropics/skills) | Impeccable |
| Design QA & Critic | [Hallmark](https://github.com/Nutlope/hallmark) | Apple Design Skill |

The bundled policy maps one default skill per capability. Leadership can grant an active option to a role in `.design-factory/policy.json`; candidate entries remain unavailable until reviewed and activated.

#### Verified candidates (inactive)

These nine entries have a reviewed upstream reference and license recorded in the catalog. Verification is metadata review only: versions remain unpinned, the skills are not installed, and they cannot be selected until leadership activates them and grants the skill to a role. `design-factory skills --all` shows each verification record and its evidence links.

| Skill | Verified source | License | Review note |
|---|---|---|---|
| Emil Kowalski Skills | [emilkowalski/skills](https://github.com/emilkowalski/skills) | MIT | Collection source |
| Motion Design Skill | [theatlasteam/motion-design-skill](https://github.com/theatlasteam/motion-design-skill) | MIT | Direct source, not the curator list |
| Scroll 3D World | [instax-dutta/scroll-3d-world](https://github.com/instax-dutta/scroll-3d-world) | MIT | Named skill and license present |
| Scroll Craft | [nateherkai/scroll-craft](https://github.com/nateherkai/scroll-craft) | MIT | Direct skill repository |
| Scroll Experience Skills | [vibeship-spawner-skills](https://github.com/vibeforge1111/vibeship-spawner-skills) | Apache-2.0 | Bundle metadata identifies Vibeship as source; preserve upstream notices |
| SwiftUI Design Skill | [Wholiver/swiftui-design-skill](https://github.com/Wholiver/swiftui-design-skill) | MIT | Direct skill source |
| Three.js Skills | [wolffe/three.js-skills](https://github.com/wolffe/three.js-skills) | MIT | Selected the Claude Code and Codex collection |
| UI/UX Pro Max | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | Official source |
| Unslop | [loveconnor/unslop](https://github.com/loveconnor/unslop) | CC-BY-4.0 | Attribution required; not an OSI-approved software license |

#### Other registered candidates

These candidates reflect other projects discussed in the design-factory plan. Their listed repositories are discovery references, not approval; source identity and license still need review. Candidate status keeps them out of task packets.

| Area | Candidate skills | Upstream reference |
|---|---|---|
| Native Apple design | Apple HIG Skills | [carlosziegler/apple-hig-skills](https://github.com/carlosziegler/apple-hig-skills) |
| Interaction and motion | GSAP Skills; Make Interfaces Feel Better; Jakub Krehel Skills | [greensock/GSAP](https://github.com/greensock/GSAP); [awesome-ui-motion-skills](https://github.com/romanticamaj/awesome-ui-motion-skills); [jakubkrehel/skills](https://github.com/jakubkrehel/skills) |
| Scroll experiences | Scroll World | [attentiondotnet/scroll-world](https://github.com/attentiondotnet/scroll-world) |
| Mobile and multimodal design | AppLlama Skills; Huashu Design | Huashu: [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design); AppLlama source unresolved |
| Design-system and quality skills | UX/UI Agent Skills (XIAS) | [plugin87/ux-ui-agent-skills](https://github.com/plugin87/ux-ui-agent-skills) |

#### Tool integrations (separate from skills)

These projects were also part of the plan, but they provide tools or runtimes rather than agent instructions. Keep them in the integration layer so they do not count toward skill-context budgets:

| Integration | Purpose | Reference |
|---|---|---|
| Figma MCP | Read and work with Figma design context | [figma/mcp-server-guide](https://github.com/figma/mcp-server-guide) |
| Playwright | Browser automation and visual checks | [microsoft/playwright](https://github.com/microsoft/playwright) |
| axe-core | Automated accessibility checks | [dequelabs/axe-core](https://github.com/dequelabs/axe-core) |
| Storybook | Isolated component development and validation | [storybookjs/storybook](https://github.com/storybookjs/storybook) |
| Sentinel | Visual regression checks | [essandhu/Sentinel](https://github.com/essandhu/Sentinel) |
| OpenDesigner | Design-system generation; source needs verification | Upstream unresolved |
| designlang | Design-system extraction CLI/MCP; source needs verification | Upstream unresolved |

```sh
npx skills add Leonxlnx/taste-skill --skill design-taste-frontend -a claude-code -a codex
npx skills add Owl-Listener/designer-skills --skill information-architecture -a claude-code -a codex
npx skills add anthropics/skills --skill frontend-design -a claude-code -a codex
npx skills add nutlope/hallmark --skill hallmark -a claude-code -a codex
npx impeccable install
```

Run only the install commands for skills your leadership policy allows. These upstream projects have their own licenses and may change; review and pin the version you approve. `npx impeccable install` requires Node.js. The factory discovers each selected `SKILL.md` on demand, so installing a skill does not load its instructions into every task.

Create a task JSON file, then run it through an installed agent:

```sh
design-factory run .design-factory/example-task.json --runtime codex
design-factory run .design-factory/example-task.json --runtime claude-code
design-factory run .design-factory/example-task.json --runtime puku-cli
```

The target defaults to the current directory; use `--cwd /path/to/repo` to select another one. Codex runs in its `workspace-write` sandbox with on-request approvals. Claude Code inherits its configured permission behavior; use `--permission-mode acceptEdits` when you want it to apply file edits. Do not select `bypassPermissions` unless you intend to remove the agent's normal permission prompts. `--runtime-command` supports other CLIs; use a `{prompt}` placeholder or a command that reads `-` from stdin. For example, `design-factory run .design-factory/example-task.json --runtime custom --runtime-command 'my-agent --prompt {prompt}'`. All invocations use argument arrays without a shell.

Each task run writes `.design-factory/runs/<task>-<timestamp>/assignment.json`, `trace.log`, `result.md`, and `run.json`. These files preserve the exact selected skills, budget, command, trace, and result for review. Add `.design-factory/runs/` to `.gitignore` if task context should stay local.

Run the complete staged new-product workflow:

```sh
design-factory workflow --brief "A responsive billing dashboard for finance teams" --execute --runtime codex
```

The runner executes ready stages in order and writes outputs under `artifacts/design-factory/<workflow>-<brief-id>/`. It pauses after visual direction and requires you to inspect the artifact before continuing:

```sh
design-factory workflow --brief "A responsive billing dashboard for finance teams" --execute --runtime codex --approve direction
```

The second command resumes persisted workflow state and approves only the named human gate. Stage traces and approval history live under `.design-factory/workflows/`; outputs are isolated by workflow and brief under `artifacts/design-factory/`. If a stage fails to create its declared artifact, the workflow stops. You can still export a dry plan with `design-factory workflow --brief "..."`; it emits packets only for ready stages. Use `--cwd`, `--artifacts-root`, and `--runtime claude-code` to change the target, artifact root, or runtime. Workflow artifact roots must remain inside the target repository so the agent sandbox can write to them.

Check a task and its artifact inputs before dispatch:

```sh
design-factory evaluate --task .design-factory/example-task.json --artifacts-root .
```

Exit code is `0` when checks pass, `1` when evaluation finds policy or artifact errors, and `2` for invalid input/configuration.

## Leadership controls

Edit `.design-factory/policy.json` to decide which role may invoke each skill, select per-capability defaults, set token limits, and determine which roles require separate approvals. A task may include `approval_grants` for explicit, auditable exceptions; it cannot activate an inactive skill. Unknown skills are rejected. Verification and invocation status are separate: `verification.status: "verified"` records reviewed source and license evidence, while only `status: "active"` makes a skill eligible for role policy. Leadership must also grant an active skill to a role before it can be invoked. If a selected skill has no instruction file in project or user skill directories, the packet includes its source, license, and a suggested install command. The role checks runtime availability; if absent, it asks the user before installing and pauses task work until the skill is available or the user explicitly chooses to proceed without it.

The global defaults limit tasks to two skills and one specialist. Role limits can be lower. The active skill set is the explicit `requested_skills` list, or the role defaults matching the task's `capabilities`. No automatic search across the catalog occurs. Dependencies are resolved in order and cycles are rejected. Skills with overlapping capabilities are rejected. The selected instruction text is estimated at roughly four characters per token and compared with its leadership-maintained `context_tokens` estimate. That estimate is checked against the task's skill-context budget before the packet is returned; keep it conservative for the runtime version being used. Entries invoked by ID without a local instruction file rely on the runtime's installed skill and the registry estimate, so update the estimate when you pin or upgrade that installation.

To add a skill, add a registry entry in `.design-factory/skills.json`, including its upstream repository, exact reviewed version or commit, license, capability, dependencies, permissions, and status. Add an `instruction_path` only when the runtime needs the factory to load a local instruction file. When omitted, the factory checks only the selected skill's `SKILL.md` under `.agents/skills/`, `.claude/skills/`, or `.codex/skills/` in the target repo or home directory. Then grant the ID to the intended role in policy. Keep upstream license notices with any locally stored skill content. Never set a candidate to active before reviewing the actual upstream project and its terms.

The catalog includes skills referenced by the plan and records verification evidence where reviewed. Verification currently follows each repository's `main` branch and does not pin a commit; version values remain `untracked` until leadership pins an exact release or commit. No third-party skill is downloaded or vendored by this project. Install only the skills leadership activates into the runtime's standard skill directory, or set their `instruction_path` in the local registry.

## Task format

```json
{
  "id": "billing-dashboard-refresh",
  "title": "Refresh the billing dashboard",
  "description": "Improve the billing overview for finance admins.",
  "role": "creative-designer",
  "capabilities": ["visual-direction"],
  "requested_skills": [],
  "token_budget": 8000,
  "context": {"platform": "responsive web"},
  "artifacts": [],
  "approval_grants": []
}
```

`requested_skills` is optional. When non-empty, it replaces role defaults and is still subject to role authorization, approval, overlap, specialist, and budget checks. `context` should contain only the structured information needed for this assignment. Artifact paths are references handed to the runtime; evaluation can check them with `--artifacts-root`.

## Runtime packet contract

The adapters serialize a versioned JSON object with task description, role, allowed skill IDs and any selected instruction text, budget, artifact inputs, and expected output. Claude Code and Puku CLI packets use `agent`, `allowed_skills`, and `skill_instructions`; Codex uses `developer_instructions`, `skills`, and separate budget/artifact fields. The `run` command invokes the local CLI without broad permission bypass flags. Codex uses `codex exec --json` and its workspace-write sandbox; Claude and Puku use print mode with JSON output. Prompts request only policy-selected skills. Run artifacts retain the raw trace.

## Evaluation and extension

`design-factory evaluate` checks role grants, active registry references, default mappings, and optional task/artifact readiness. It is deterministic and does not inspect unrelated skill content. Benchmark data is an operator-maintained registry field; evaluation results can be added there by a separate benchmark runner. The workflow JSON is the canonical stage graph and can be replaced with project-specific flows.

The main library entry points are `SkillRegistry`, `PolicyEngine`, `SkillOrchestrator`, `Workflow`, and the `ClaudeCodeAdapter` / `CodexAdapter` classes. Registry and policy formats carry `schema_version` for future migrations.
