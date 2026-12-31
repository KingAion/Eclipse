<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="Docs/assets/logo-dark.png">
    <img src="Docs/assets/logo.png" width="144" alt="Eclipse">
  </picture>
</p>

<h1 align="center">Eclipse</h1>
<p align="center"><em>An AI agent skill that tracks which facts a decision depends on.</em></p>

<p align="center">
  <a href="https://github.com/KingAion/Eclipse/stargazers"><img src="https://img.shields.io/github/stars/KingAion/Eclipse?style=flat-square&amp;color=090b14&amp;label=stars" alt="GitHub stars"></a>
  <a href="#install"><img src="https://img.shields.io/badge/works%20with-5%20agents-090b14?style=flat-square" alt="Works with five agents"></a>
  <a href="Docs/en/INSTALL.md"><img src="https://img.shields.io/badge/python-3.9%2B-090b14?style=flat-square" alt="Python 3.9+"></a>
  <a href="Docs/en/INSTALL.md"><img src="https://img.shields.io/badge/platform-macOS%20%7C%20Linux-090b14?style=flat-square" alt="macOS / Linux"></a>
  <a href="LICENSE"><img src="Docs/assets/license-mit.svg" height="20" alt="MIT License"></a>
</p>
<p align="center">
  <a href=".codex/">Codex</a> · <a href=".claude-code/">Claude Code</a> · <a href=".gemini-cli/">Gemini CLI</a> · <a href=".opencode/">OpenCode</a> · <a href=".hermes-agent/">Hermes Agent</a>
</p>
<p align="center">
  <a href="Docs/ru/README.md">Русский</a> · <a href="#install">Install</a> · <a href="#commands">Commands</a> · <a href="Docs/">Docs</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="#faq">FAQ</a>
</p>

<p align="center">
  <img src="Docs/assets/hero.png" width="880" alt="When the facts change, find out which decisions still hold. Friday delivery is confirmed again when the backup carrier accepts.">
</p>

## How it works

**Light** checks facts and exceptions in the conversation. **Full** links decisions to evidence in files and flags the checks to repeat when a source changes. The local controller can only check dependencies the agent records.

[Read the skill](skills/eclipse-v6/SKILL.md) · [Full protocol](skills/eclipse-v6/references/full.md) · [Controller](skills/eclipse-v6/scripts/loop.py) · [v6 notes](Docs/en/v6.md)

## Before and after

**Can we promise Friday delivery?** Either carrier can deliver the order. When one cancels, the deadline stays open until the other replies.

<p align="center"><img src="Docs/assets/states.png" width="880" alt="Delivery changes from pass to unknown when the carrier cancels, then back to pass once the backup confirms Friday."></p>

<details>
<summary>Delivery decisions in text</summary>

| What changed | Delivery | What to tell the customer |
| --- | --- | --- |
| The priority slot was confirmed | `pass` | “We can deliver on Friday.” |
| The carrier withdrew the slot | `unknown` | “We're checking whether the backup can deliver on Friday.” |
| The backup confirmed Friday | `pass` | “Friday is confirmed with the backup carrier.” |

</details>

[Run this example offline](#try-it-offline) · [See the source](examples/delivery.py)

## Install

Use Python 3.9+ on macOS or Linux. Clone the repository once.

```sh
git clone https://github.com/KingAion/Eclipse.git
cd Eclipse
```

Choose **one** row. Run its command from the checkout, then restart your client. Each client name opens its own folder.

| Client | Install for your account | Project setup and hooks |
| --- | --- | --- |
| [Codex](.codex/) | `python3 -B scripts/install.py --host codex --user` | [Codex guide](Docs/en/INSTALL.md#codex) |
| [Claude Code](.claude-code/) | `python3 -B scripts/install.py --host claude --user` | [Claude Code guide](Docs/en/INSTALL.md#claude-code) |
| [Gemini CLI](.gemini-cli/) | `python3 -B scripts/install.py --host gemini --user` | [Gemini CLI guide](Docs/en/INSTALL.md#gemini-cli) |
| [OpenCode](.opencode/) | `python3 -B scripts/install.py --host opencode --user` | [OpenCode guide](Docs/en/INSTALL.md#opencode) |
| [Hermes Agent](.hermes-agent/) | `python3 -B scripts/install.py --host hermes --user` | [Hermes guide](Docs/en/INSTALL.md#hermes-agent) |

## Commands

Put the command first, followed by your task.

| Client | Quick check | Check linked evidence |
| --- | --- | --- |
| Codex | `$eclipse-light` | `$eclipse-full` |
| Claude Code, Gemini CLI, OpenCode, Hermes Agent | `/eclipse-light` | `/eclipse-full` |

```text
$eclipse-light Our priority carrier cancelled. The backup hasn't replied. What can we promise?
/eclipse-full Compare the revised carrier file with the contract. Which commitments need a new check?
```

Codex also accepts `$eclipse-v6` and `$eclipse-v6 Loop Full`. [Terminal shortcuts](Docs/en/INSTALL.md#codex)

## Try it offline

From the checkout, run the delivery example before installing anything. It uses a temporary folder, needs no API key and makes no network requests.

```sh
python3 -B examples/delivery.py
```

```text
Priority available       pass     []
Priority withdrawn       unknown  [['backup', 'unknown']]
Backup confirmed         pass     []
```

## FAQ

<details>
<summary>Which folder do I need?</summary>

Choose the folder named after your client for its setup, configuration and command template. Keep the full checkout for installation. All five clients share [one skill](skills/eclipse-v6/SKILL.md) and [one installer](scripts/install.py).

</details>

<details>
<summary>Do I need hooks or permission to write files?</summary>

Light works inline. Full can report gaps inline when local writes are unavailable. Hooks are optional. A [command guard](Docs/en/v6.md#command-guards) follows the exact registered command across tasks in one project and session. Review the event handlers before enabling them.

</details>

<details>
<summary>Where is the journal?</summary>

The controller stores local state in `.loop-v6/` in the target project. Keep credentials and sensitive data out of journal IDs and command arguments. [Updates and removal](Docs/en/INSTALL.md#updates)

</details>

## License

Eclipse is available under the [MIT License](LICENSE). You can use, modify and distribute it, including in commercial products. Keep the copyright and permission notices in all copies or substantial portions of the software.

The installer includes the license in `skills/eclipse-v6/LICENSE` for all five clients.

---

[Documentation](Docs/) · [Offline tests](tests/) · [Skill benchmarks](benchmarks/) · [Mode definitions](scripts/modes.json) · [Brand assets](Docs/assets/)
