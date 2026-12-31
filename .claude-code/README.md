# Eclipse for Claude Code

[All clients](../README.md) · [Installation](../Docs/en/INSTALL.md#claude-code) · [Русский](../Docs/ru/INSTALL.md#claude-code) · [Tests](../tests/claude-code/)

## Install

Run this from the Eclipse checkout with Python 3.9+ on macOS or Linux. Replace the example path with an existing project. Use `--user` instead of `--project "/path/to/project"` for your profile.

```sh
python3 -B scripts/install.py --host claude --project "/path/to/project"
```

In Claude Code, type `/eclipse-`. Both shortcuts require explicit invocation. The main skill remains available as `/eclipse-v6`.

## Try it

```text
/eclipse-light The main carrier cancelled. The backup has yet to reply. Can we promise Friday?
/eclipse-full Check the updated delivery schedule against the contract. List commitments we can still meet.
```

The shortcut receives the task through `$ARGUMENTS` and resolves the Full protocol using `${CLAUDE_SKILL_DIR}`.

## Optional hooks

Run this from the checkout to install or update project hooks.

```sh
python3 -B scripts/install.py --host claude --project "/path/to/project" --hooks
```

The installer adds missing handlers to `.claude/settings.local.json`. Existing permissions and other hooks stay in place. It upgrades unmodified files from `fa5778f` and `37d5af8` in place. Keep your journal. A leftover `settings.eclipse-v6.candidate.json` from an older install is ignored. Do not merge it again.

Open `/hooks` in the target project and check `PreToolUse` for Bash, `Stop`, `UserPromptSubmit` and `UserPromptExpansion`. Review the handlers before trusting them. Settings policy and client support can affect which events actually run. See the [Claude Code hook reference](https://code.claude.com/docs/en/hooks).

### Returning after a question

`close needs_input` followed by `Stop` leaves exact command guards in effect for the same project and session. Use `resume` and `show` with the same `--session` to continue that task. A reply alone never changes a fact.

Use `begin` for a separate task. Even if both tasks use a fact called `approved`, the command still checks the original fact. Inspect the old restriction with [`guards` and `--scope`](../Docs/en/v6.md#command-guards). A new task keeps the first allowed attempt spent under `--once`, including after a failure.

### VS Code

The [expansion hook](https://code.claude.com/docs/en/hooks#userpromptexpansion) reads the slash command name and arguments directly. The submit hook also handles leading editor tags and standalone file paths. It does not scan arbitrary selections for commands. On clients without expansion events, send the command on its own if the editor adds unstructured text. When both events arrive with the same prompt ID, a temporary empty marker prevents repeated hints.

## Files

The installer combines the [shared skill](../skills/eclipse-v6/SKILL.md) with the files in this folder. Install it from the full checkout so the [controller](../skills/eclipse-v6/scripts/loop.py) and [Full protocol](../skills/eclipse-v6/references/full.md) are included.

[Client settings](client.json) · [Command template](SKILL.md.in) · [Light and Full prompts](../scripts/modes.json)
