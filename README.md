# Eclipse

**A Codex skill for decisions that depend on changing evidence.**

[Русская версия](i18n/README.ru.md) · [Install](INSTALL.md) · [Light and Full](INSTALL.md#modes) · [Quick start](#quick-start) · [Demo](#run-the-example) · [How it works](#how-it-works)

[Codex](INSTALL.md#codex) · [Claude Code](INSTALL.md#claude-code) · [Gemini CLI](INSTALL.md#gemini-cli) · [OpenCode](INSTALL.md#opencode) · [Hermes Agent](INSTALL.md#hermes-agent)

A carrier withdraws a delivery slot. The backup carrier has yet to confirm. Can you promise delivery? Eclipse keeps the backup open, flags the missing confirmation and preserves unrelated checks.

| Event | Delivery status | What needs attention |
| --- | --- | --- |
| The priority slot is available | `pass` | Nothing |
| The carrier withdraws the slot | `unknown` | Confirm the backup |
| The backup accepts | `pass` | Nothing |

## Quick start

Clone Eclipse and install the skill into your project. The local controller uses Python 3.9+ on macOS or Linux and the standard library.

```sh
git clone https://github.com/KingAion/Eclipse.git
cd Eclipse
python3 -B scripts/install.py --project "/path/to/project"
```

Open the target project in Codex and invoke the installed skill by its release identifier.

```text
$eclipse-v6 A delivery was approved because either carrier could take it.
The priority slot was just cancelled. The backup has not replied.
What can we still conclude, and what should we verify?
```

For a project with several sources, use the Full protocol.

```text
$eclipse-v6 Loop Full
Read the requirements and the revised carrier file. Identify affected commitments.
Keep unaffected checks, report missing evidence and do not submit any orders.
```

Use `python3 -B scripts/install.py --user` to install for the current user. For optional project hooks add `--hooks` to the project install command. Review the generated commands in the target project before enabling them. An existing `.codex/hooks.json` is preserved. The installer writes proposed additions to `.codex/hooks.loop-v6.candidate.json` for manual merging.

## Run the example

The example uses a temporary folder. It works before installation, without a model, API keys or network access.

```sh
python3 -B examples/delivery.py
```

```text
Priority available       pass     []
Priority withdrawn       unknown  [['backup', 'unknown']]
Backup confirmed         pass     []
```

Inspect [the example](examples/delivery.py) to see how a JSON value becomes a fact, how two alternatives support one goal, and how the controller reacts to a change.

## How it works

The skill gives Codex instructions for short checks. In Full mode the agent can record explicit evidence and relationships in a local journal. The Python controller evaluates the relationships the agent supplies.

```mermaid
flowchart LR
    A["carrier.json · /priority"] --> B["Priority slot"]
    C["Backup confirmation"] --> D{"Either carrier"}
    B --> D
    D --> E["Delivery possible"]
    F["Separate invoice check"] --> G["Invoice verified"]
```

| Operation | Purpose |
| --- | --- |
| `begin`, `fact` | Register goals and evidence with a status of `pass`, `fail` or `unknown`. |
| `link all`, `link any` | Express required checks and alternatives. |
| `coverage`, `show` | Inspect the evidence for each goal and the checks holding it up. |
| `guard` | With a trusted pre-tool hook, gate an exact registered command. |
| `resume`, `close` | Recover local state and record a supported outcome. |

See the [skill instructions](skills/eclipse-v6/SKILL.md) and [controller protocol](skills/eclipse-v6/references/full.md) for the exact command syntax.

## Limits and data handling

- The agent or caller chooses which facts to record. The controller cannot discover an omitted dependency or establish that a source is truthful.
- Automatic JSON comparisons require an explicit pointer and an expected value. Independent checks support local files up to 1 MiB. Missing fields remain unresolved. Recheck unknown and dependent facts explicitly.
- Keep `.loop-v6/` local. Use non-sensitive identifiers, file paths and expected values. Command arguments may appear in shell history.
- Hook behavior depends on which events the client delivers. A command guard covers only the registered command in that session. It provides no general sandbox. The controller itself does not execute guarded commands.
- The skill works through instructions and local tools. It has no access to model weights or internal attention.

## Development

[Skill](skills/eclipse-v6/SKILL.md) · [v6 notes](docs/v6.md) · [Controller](skills/eclipse-v6/scripts/loop.py) · [Adapters](adapters/) · [Modes](scripts/modes.json) · [Installer](scripts/install.py) · [Tests](tests/)

```sh
python3 -B -m unittest discover -s tests -v
```

The tests use disposable directories and exercise the shipped controller and installer. The installed skill directory and the name in `SKILL.md` must both match `eclipse-v6`.
