# Eclipse for Codex

[All clients](../README.md) · [Installation](../Docs/en/INSTALL.md#codex) · [Русский](../Docs/ru/INSTALL.md#codex) · [Tests](../tests/codex/)

## Install

Run this from the Eclipse checkout with Python 3.9+ on macOS or Linux. Replace the example path with an existing project. Use `--user` instead of `--project "/path/to/project"` for your profile.

```sh
python3 -B scripts/install.py --host codex --project "/path/to/project"
```

Open `/skills` in Codex and look for `eclipse-v6`, `eclipse-light` and `eclipse-full`.

## Try it

```text
$eclipse-light The main carrier cancelled. The backup has yet to reply. Can we promise Friday?
$eclipse-full Check the updated delivery schedule against the contract. List commitments we can still meet.
```

The original `$eclipse-v6` entry is still available. To launch a task from your project terminal, run `node /path/to/Eclipse/.codex/eclipse.js /eclipse-light "Check the deadline"`.

## Optional hooks

With `--project`, add `--hooks` to write `.codex/hooks.json` or a separate candidate file. Review the commands before enabling them.

## Files

The installer combines the [shared skill](../skills/eclipse-v6/SKILL.md) with the files in this folder. Install it from the full checkout so the [controller](../skills/eclipse-v6/scripts/loop.py) and [Full protocol](../skills/eclipse-v6/references/full.md) are included.

[Client settings](client.json) · [Command template](SKILL.md.in) · [Light and Full prompts](../scripts/modes.json) · [Codex metadata](agents/openai.yaml) · [Terminal launcher](eclipse.js)
