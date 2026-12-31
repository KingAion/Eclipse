<p align="center">
  <img src="Docs/assets/eclipse.svg" width="100%" alt="Eclipse">
</p>

<h1 align="center">Eclipse</h1>
<p align="center">
  <a href="LICENSE"><img src="Docs/assets/license-mit.svg" alt="MIT License"></a>
</p>
<p align="center"><strong>When the facts change, find out which decisions still hold.</strong></p>
<p align="center">
  <a href=".codex/">Codex</a> · <a href=".claude-code/">Claude Code</a> · <a href=".gemini-cli/">Gemini CLI</a> · <a href=".opencode/">OpenCode</a> · <a href=".hermes-agent/">Hermes Agent</a>
</p>
<p align="center">
  <a href="Docs/ru/README.md">Русский</a> · <a href="#install">Install</a> · <a href="#commands">Commands</a> · <a href="Docs/">Docs</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="#faq">FAQ</a>
</p>

Eclipse is a skill for decisions that depend on changing evidence. It helps an agent distinguish a failed option from a missing confirmation. In Full mode a local Python controller checks the dependencies the agent records.

## Before and after

**Can we promise Friday delivery?** Either carrier can fulfil the order. The priority carrier cancels. The backup has yet to reply.

| What changed | Delivery | What to tell the customer |
| --- | --- | --- |
| The priority slot was confirmed | `pass` | “We can deliver on Friday.” |
| The carrier withdrew the slot | `unknown` | “We're checking whether the backup can deliver on Friday.” |
| The backup confirmed Friday | `pass` | “Friday is confirmed with the backup carrier.” |

[Run this example offline](#try-it-offline) · [See the source](examples/delivery.py)

## How it works

**Light** checks the facts and exceptions in the conversation. **Full** can record evidence from files, track alternatives and flag dependent checks when a source changes. The agent chooses what to record. An omitted dependency can still lead to a wrong answer.

[Read the skill](skills/eclipse-v6/SKILL.md) · [Full protocol](skills/eclipse-v6/references/full.md) · [Controller](skills/eclipse-v6/scripts/loop.py) · [v6 notes](Docs/en/v6.md)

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

[Documentation](Docs/) · [Offline tests](tests/) · [Skill benchmarks](benchmarks/) · [Mode definitions](scripts/modes.json)
