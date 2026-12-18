---
name: design-factory
description: Run a design or frontend request through the Design Factory role and skill policy.
disable-model-invocation: true
---

# Design Factory request

Use the Design Factory policy and complete the request in the current session. Do not start another agent session or delegate to extra agents.

1. Confirm the current directory is the target repository and the `design-factory` CLI is installed. If missing, tell the user to install it with `pipx install git+https://github.com/raihankhan/design-factory.git` or from a local checkout, then stop.
2. Choose the runtime for this session: `claude-code`, `codex`, or `puku-cli`. Choose one role and one capability using the repository policy or bundled defaults: `design-engineer` / `frontend-implementation` for UI implementation; `product-ux-designer` / `product-ux` for flows or information architecture; `creative-designer` / `visual-direction` for visual direction; `design-systems-engineer` / `design-system-refinement` for tokens or components; `design-qa` / `visual-review` for critique.
3. Do not run `design-factory init` automatically. Create `.design-factory/runs/requests/<task-id>/task.json` with the request, role, capability, relevant context, empty `requested_skills` and `approval_grants`, and necessary artifacts. Ensure `.design-factory/.gitignore` includes `runs/`, preserving existing rules. Use a short lowercase hyphenated task ID.
4. Run `design-factory plan .design-factory/runs/requests/<task-id>/task.json --runtime <runtime> --output .design-factory/runs/requests/<task-id>/packet.json`. Stop on policy or budget errors. Read the packet.
5. Follow only the selected skills. Use supplied instructions when present. If instructions are empty, check whether the exact skill is available in this runtime. If unavailable, ask whether to install it, using `missing_local_skills` for its source, license, and suggested command. Wait for a yes before installing and verify availability afterward. If declined, stop unless the user explicitly chooses to continue without it.
6. Complete the assignment in this session. Respect repository instructions and normal permission prompts. Do not launch a nested `design-factory run` session.
7. Summarize the role, selected skills, changes, and checks actually performed.
