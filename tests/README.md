# Offline tests

[Home](../README.md) · [Client files](../Docs/) · [Skill benchmarks](../benchmarks/)

Run from the root of the checkout with Python 3.9+ on macOS or Linux. Node.js is needed for the OpenCode plugin and Codex terminal launcher checks. The suite skips those two tests if Node.js is unavailable.

```sh
python3 -B -m unittest discover -s tests -v
```

| Suite | Coverage |
| --- | --- |
| [Skill and controller](test_skill.py) | Evidence changes, cycles, session guards, journal upgrades, concurrent attempts and the delivery example |
| [Client integration](test_ports.py) | Temporary project and profile installs, shortcut rendering, optional hooks, session isolation and plugin callbacks |
| [Navigation](test_docs.py) | Language switches, path case, client pages and anchors |

## Client fixtures

Each `install.json` lists the expected paths for project and profile installs. The integration suite compares these paths with the actual files and checks which files optional hooks add. Keep the fixtures independent from the installer.

| Client | Expected files | Additional checks |
| --- | --- | --- |
| [Codex](../.codex/) | [codex](codex/install.json) | Skill discovery metadata and terminal arguments |
| [Claude Code](../.claude-code/) | [claude-code](claude-code/install.json) | Bash, Stop, task changes, VS Code context and settings merge |
| [Gemini CLI](../.gemini-cli/) | [gemini-cli](gemini-cli/install.json) | TOML commands, BeforeAgent / AfterAgent and task changes |
| [OpenCode](../.opencode/) | [opencode](opencode/install.json) | [Plugin callbacks](opencode/plugin.mjs) |
| [Hermes Agent](../.hermes-agent/) | [hermes-agent](hermes-agent/install.json) | Profile plugin and terminal events |

Place new native fixtures beside the corresponding `install.json`. Keep Python test modules at the top level of `tests/` for automatic discovery. This suite uses local files and simulated events. It makes no model calls.
