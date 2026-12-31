# Eclipse for Hermes Agent

[All clients](../README.md) · [Installation](../Docs/en/INSTALL.md#hermes-agent) · [Русский](../Docs/ru/INSTALL.md#hermes-agent) · [Tests](../tests/hermes-agent/)

## Install

Run this from the Eclipse checkout with Python 3.9+ on macOS or Linux.

```sh
python3 -B scripts/install.py --host hermes --user
```

Start Hermes or run `/reload skills` and check the two slash commands. The installer uses the active `HERMES_HOME` profile.

## Try it

```text
/eclipse-light The main carrier cancelled. The backup has yet to reply. Can we promise Friday?
/eclipse-full Check the updated delivery schedule against the contract. List commitments we can still meet.
```

For a trusted workspace with project skills enabled, use `--project "/path/to/project"` in place of `--user`. The local plugin is available only in the profile.

## Optional hooks

The optional plugin requires `--user --hooks`. Review it before running `hermes plugins enable eclipse-v6`. Start `ECLIPSE_ROOT="$PWD" hermes` from the intended local project. Close Full tasks explicitly.

## Files

The installer combines the [shared skill](../skills/eclipse-v6/SKILL.md) with the files in this folder. Install it from the full checkout so the [controller](../skills/eclipse-v6/scripts/loop.py) and [Full protocol](../skills/eclipse-v6/references/full.md) are included.

[Client settings](client.json) · [Command template](SKILL.md.in) · [Light and Full prompts](../scripts/modes.json) · [Plugin manifest](plugins/eclipse-v6/plugin.yaml) · [Callbacks](plugins/eclipse-v6/__init__.py)
