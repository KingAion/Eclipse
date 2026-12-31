# Full · linked work with authorized tools

Use this mode when explicitly requested or for a consequential multi-step task with tool access. Honor requests for analysis only. Work inline if tools or local writes are unavailable and identify unverified results. Do not copy prompts, secrets, file content, shell output or private reasoning into the journal.

Use available checks relevant to this task. Route hints are advisory. Read decisive sections, overrides and cross-references, or the whole source for a complete audit. Block only dependents. Resolve missing evidence.

## Local controller

From the project root run `python3 -I -B <skill-dir>/scripts/loop.py`. Use CODEX_THREAD_ID or `--session <unique-id>` before commands. Keep root and session fixed. State in .loop-v6/. Short ASCII IDs and relative sources only. A delta replaces prior deltas against its base (g goals, i issues, null clears). On more, lost base or compaction, use show.

- `begin choice receipt` registers required results. Map each to a check and source. Inspect missing links with `coverage`. After interruption use `resume`, then `show`. Check coverage separately from success.
- `fact cost pass budget.row5 --source budget.csv` records pass/fail/unknown against versioned evidence. For nonsecret JSON up to 1 MiB add `--pointer /limit --expect-json 42` to verify equality and recheck changed independent sources. Missing fields are unknown. Recheck dependent or unknown observations manually.
- `link vendor all cost deadline` requires both. `link choice any vendor backup` permits alternatives. Missing inputs stay unknown. Keep decisive links only.
- `fact receipt pass test.invoice --after choice` requires rechecking when upstream evidence changes. Small JSON sources ignore layout and key order. Preserve unchanged siblings. Recheck reopened alternatives. Issues show decisive inputs.
- Optional with trusted Codex hooks only, `guard choice 'python3 build.py' --once` binds the exact Bash command to a prerequisite. Use only for an already authorized operation. The controller never runs the command. The first allowed attempt consumes --once even if interrupted. Ordinary tools and unregistered commands remain outside this check. Verify the effect independently.
- Guards and attempts persist across Stop, Light and new tasks in this project and session. After closing a task, `begin` isolates new facts. For a prior command, check `guards 'python3 build.py'`. If retained, use its scope number in `--scope 1 coverage` and `--scope 1 fact …`. Preserve dependencies and source arguments. Update only with verified evidence. Never retry a spent attempt.

## Finish

Match each requirement to fresh evidence and each result to scope. Verify effects, not exit codes. Reproduce fixes and check regressions. Preserve numbers, units, exceptions and negations. Stop once proven. Match the requested format.

Use `close verified` only if all goals pass. Otherwise close with a reason ID. Use `needs_input` for pivotal gaps, `infeasible` if every goal and alternative fails, else `unverified`. One targeted correction at most. Report unresolved gaps. Hooks cannot certify source truth.
