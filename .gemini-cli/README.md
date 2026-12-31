# Eclipse for Gemini CLI

[All clients](../README.md) · [Installation](../Docs/en/INSTALL.md#gemini-cli) · [Русский](../Docs/ru/INSTALL.md#gemini-cli) · [Tests](../tests/gemini-cli/)

## Install

Run this from the Eclipse checkout with Python 3.9+ on macOS or Linux. Replace the example path with an existing project. Use `--user` instead of `--project "/path/to/project"` for your profile.

```sh
python3 -B scripts/install.py --host gemini --project "/path/to/project"
```

Run `/commands list` and `/skills list`. If this project also has `.agents/skills/eclipse-v6`, check which skill Gemini CLI selected.

## Try it

```text
/eclipse-light The main carrier cancelled. The backup has yet to reply. Can we promise Friday?
/eclipse-full Check the updated delivery schedule against the contract. List commitments we can still meet.
```

Gemini CLI reads both TOML shortcuts from `.gemini/commands/`. The task is passed through `{{args}}`.

## Optional hooks

For shell checks and the AfterAgent event, add `--hooks` to a project install. Review `.gemini/settings.json` or the separate candidate file.

## Files

The installer combines the [shared skill](../skills/eclipse-v6/SKILL.md) with the files in this folder. Install it from the full checkout so the [controller](../skills/eclipse-v6/scripts/loop.py) and [Full protocol](../skills/eclipse-v6/references/full.md) are included.

[Client settings](client.json) · [Command template](command.toml.in) · [Light and Full prompts](../scripts/modes.json)
