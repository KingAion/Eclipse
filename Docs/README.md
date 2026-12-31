# Eclipse documentation

[Home](../README.md) · [Русский](ru/README.md) · [Brand assets](assets/)

| Guide | English | Русский |
| --- | --- | --- |
| Overview and example | [Eclipse](../README.md) | [Обзор и пример](ru/README.md) |
| Installation and updates | [Install](en/INSTALL.md) | [Установка](ru/INSTALL.md) |
| Controller behavior | [v6 notes](en/v6.md) | [Устройство v6](ru/v6.md) |
| Changes by date | [Changelog](../CHANGELOG.md) | [История изменений](ru/CHANGELOG.md) |

## Find your client

| Client | Files and quick start | Install | Tests |
| --- | --- | --- | --- |
| Codex | [`.codex/`](../.codex/) | [English](en/INSTALL.md#codex) · [Русский](ru/INSTALL.md#codex) | [Expected files](../tests/codex/install.json) |
| Claude Code | [`.claude-code/`](../.claude-code/) | [English](en/INSTALL.md#claude-code) · [Русский](ru/INSTALL.md#claude-code) | [Expected files](../tests/claude-code/install.json) |
| Gemini CLI | [`.gemini-cli/`](../.gemini-cli/) | [English](en/INSTALL.md#gemini-cli) · [Русский](ru/INSTALL.md#gemini-cli) | [Expected files](../tests/gemini-cli/install.json) |
| OpenCode | [`.opencode/`](../.opencode/) | [English](en/INSTALL.md#opencode) · [Русский](ru/INSTALL.md#opencode) | [Expected files](../tests/opencode/install.json) |
| Hermes Agent | [`.hermes-agent/`](../.hermes-agent/) | [English](en/INSTALL.md#hermes-agent) · [Русский](ru/INSTALL.md#hermes-agent) | [Expected files](../tests/hermes-agent/install.json) |

## Where changes belong

- The [shared skill](../skills/eclipse-v6/SKILL.md), [Full protocol](../skills/eclipse-v6/references/full.md) and [controller](../skills/eclipse-v6/scripts/loop.py) define behavior across clients.
- [Mode text](../scripts/modes.json) is shared. Each client owns its `client.json`, native command template and any plugin files. The [installer](../scripts/install.py) selects just one client. The [event bridge](../scripts/bridge.py) translates events for clients outside Codex.
- Give each client a root folder named `.<client>/`. Register its installer key, add an installation fixture under `tests/<client>/` and link both language guides. Keep machine-specific paths in the installed copy.
- Add translations under `Docs/<language>/` and pair each translated page with the original. Use relative links that also work in a checkout.
- Put [offline checks](../tests/) and [skill benchmarks](../benchmarks/) in their respective directories. The [example](../examples/delivery.py) runs without a model.
