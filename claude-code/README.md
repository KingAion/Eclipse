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

For Bash checks and the Stop event, add `--hooks` to a project install. Review `.claude/settings.local.json` or the separate candidate file.

## Files

The installer combines the [shared skill](../skills/eclipse-v6/SKILL.md) with the files in this folder. Install it from the full checkout so the [controller](../skills/eclipse-v6/scripts/loop.py) and [Full protocol](../skills/eclipse-v6/references/full.md) are included.

[Client settings](client.json) · [Command template](SKILL.md.in) · [Light and Full prompts](../scripts/modes.json)
