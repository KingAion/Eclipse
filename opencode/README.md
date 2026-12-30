# Eclipse for OpenCode

[All clients](../README.md) · [Installation](../Docs/en/INSTALL.md#opencode) · [Русский](../Docs/ru/INSTALL.md#opencode) · [Tests](../tests/opencode/)

## Install

Run this from the Eclipse checkout with Python 3.9+ on macOS or Linux. Replace the example path with an existing project. Use `--user` instead of `--project "/path/to/project"` for your profile.

```sh
python3 -B scripts/install.py --host opencode --project "/path/to/project"
```

Open the project in OpenCode and type `/eclipse-` to find the two Markdown commands.

## Try it

```text
/eclipse-light The main carrier cancelled. The backup has yet to reply. Can we promise Friday?
/eclipse-full Check the updated delivery schedule against the contract. List commitments we can still meet.
```

OpenCode reads commands from `.opencode/commands/`. The task is passed through `$ARGUMENTS`.

## Optional hooks

For shell checks, add `--hooks` to a project install. Review `.opencode/plugins/eclipse-v6.js`. Close Full tasks explicitly because this adapter has no Stop event.

## Files

The installer combines the [shared skill](../skills/eclipse-v6/SKILL.md) with the files in this folder. Install it from the full checkout so the [controller](../skills/eclipse-v6/scripts/loop.py) and [Full protocol](../skills/eclipse-v6/references/full.md) are included.

[Client settings](client.json) · [Command template](command.md.in) · [Light and Full prompts](../scripts/modes.json) · [Local plugin](plugins/eclipse-v6.js)
