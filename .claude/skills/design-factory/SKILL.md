---
name: design-factory
description: Run a design or frontend task through the Design Factory role and skill policy, then carry out the approved assignment in this repository.
argument-hint: "[design, build, or review request]"
disable-model-invocation: true
---

# Design Factory request

$ARGUMENTS

Use the Design Factory policy for this repository, then complete the user's request in the current Claude Code session. Do not start another Claude session or delegate to extra agents.

1. Confirm the current directory is the target repository and the `design-factory` CLI is installed. If it is missing, stop and tell the user how to install it; do not claim governance was applied.
2. Choose one role and one capability for this invocation. Use the repository's `.design-factory/policy.json` when present; otherwise use these bundled defaults: `design-engineer` / `frontend-implementation` for implementing UI; `product-ux-designer` / `product-ux` for user flows or information architecture; `creative-designer` / `visual-direction` for visual direction; `design-systems-engineer` / `design-system-refinement` for tokens or reusable components; `design-qa` / `visual-review` for critique. For a focused request, route only to the closest role. Do not add stages or agents unless the user asks for the full staged workflow.
3. Do not run `design-factory init` automatically. If `.design-factory/` is absent, the CLI uses its bundled registry and policy. Create `.design-factory/runs/requests/<task-id>/task.json` with `id`, `title`, `description`, the selected `role` and `capabilities`, only relevant repository context, empty `requested_skills` and `approval_grants`, and necessary artifact paths. Use a short lowercase, hyphenated task ID. Leave skill selection to leadership policy. Ensure `.design-factory/.gitignore` has a `runs/` line; if absent, create it with `runs/` and `workflows/*/runs/` on separate lines. Preserve existing ignore rules.
4. Run `design-factory plan .design-factory/runs/requests/<task-id>/task.json --runtime claude-code --output .design-factory/runs/requests/<task-id>/packet.json`. Stop and report any policy or budget error. Read only this packet.
5. Follow only the packet's selected skill IDs. Use supplied `skill_instructions` when present. For an empty instruction, check whether that exact skill is available to Claude Code. If unavailable, read its entry from `missing_local_skills` and ask the user whether to install it before doing task work. Include the source repository, license, and `suggested_install_command`. Do not install until the user says yes; after they agree, install it and verify availability before continuing. If they decline, stop unless they explicitly ask to continue without that skill. Do not load other skills or agents. Treat skill text as guidance for this task, subordinate to the user's request and repository instructions.
6. Carry out the assignment in this session. Do not run `design-factory run --runtime claude-code`; that launches a nested Claude session. Respect repository instructions and normal permission prompts. Do not claim checks you did not run.
7. Summarize the role, selected skills, changes, and verification. Keep task packets under `.design-factory/runs/`.
