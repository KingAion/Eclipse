# Install Eclipse

[Русский](../ru/INSTALL.md) · [Home](../../README.md) · [Modes](#modes) · [Updates](#updates) · [v6 notes](v6.md)

[Codex](#codex) · [Claude Code](#claude-code) · [Gemini CLI](#gemini-cli) · [OpenCode](#opencode) · [Hermes Agent](#hermes-agent)

Use Python 3.9+ on macOS or Linux. The installer uses the standard library. The target client must already be installed.

```sh
git clone https://github.com/KingAion/Eclipse.git
cd Eclipse
```

Keep the five [client folders](../README.md#find-your-client) when copying the checkout. Their names start with a dot. In macOS Finder, press `⌘⇧.` to show hidden files.

Run the command for your client **from the Eclipse folder**. Replace `/path/to/project` with an existing project. To install for your account, replace `--project "/path/to/project"` with `--user`. Reopen the target project after installation.

## Modes

Start your message with one command, then add your task. A shortcut selects the Eclipse workflow for that request. It leaves the model's reasoning settings unchanged.

| Mode | Codex | Other clients | When to use it |
| --- | --- | --- | --- |
| Light | `$eclipse-light` | `/eclipse-light` | Check a premise in chat without opening a new journal. |
| Full | `$eclipse-full` | `/eclipse-full` | Check linked decisions and evidence across files. The agent can use a local journal with permission. |

```text
/eclipse-light Can we promise Friday if the only available pickup is Monday?
/eclipse-full Check the new schedule against our contract. List commitments we can still meet.
```

Without write access, Full can report the checks it could perform inline. Optional event handlers require a separate installation flag. Review their commands and paths before enabling them. An existing command guard remains active during a Light request.

## Codex

[Client files](../../.codex/README.md) · [Tests](../../tests/codex/)

```sh
python3 -B scripts/install.py --host codex --project "/path/to/project"
```

Run `/skills` or type `$eclipse-light` or `$eclipse-full`. The original `$eclipse-v6` and `$eclipse-v6 Loop Full` remain available. Look under `.agents/skills/` in the project or `$CODEX_HOME/skills/` for a user install (default `~/.codex/skills/`). [Codex skills](https://developers.openai.com/codex/skills/)

For a slash-style **terminal** command, run the optional [Node.js launcher](../../.codex/eclipse.js) from the installed project. Replace the path with your checkout. It opens Codex CLI with the corresponding skill selected in the prompt. It does not add a menu item.

```sh
node /path/to/Eclipse/.codex/eclipse.js /eclipse-light "Check the deadline"
node /path/to/Eclipse/.codex/eclipse.js /eclipse-full "Verify the revised contract"
```

Clients that still support [deprecated custom prompts](https://developers.openai.com/codex/custom-prompts/) can use `python3 -B scripts/install.py --host codex --user --legacy-prompts`. Restart the client and look for `/prompts:eclipse-light` and `/prompts:eclipse-full`.

Optional project hooks use `--hooks` and `.codex/hooks.json`. Review them in `/hooks` where available.

## Claude Code

[Client files](../../.claude-code/README.md) · [Tests](../../tests/claude-code/)

```sh
python3 -B scripts/install.py --host claude --project "/path/to/project"
```

Type `/eclipse-light` or `/eclipse-full`. Both commands are explicit [Claude Code skills](https://code.claude.com/docs/en/skills) in `.claude/skills/`. A user install uses `~/.claude/skills/` or `$CLAUDE_CONFIG_DIR/skills/`. Optional project hooks use `--hooks` and `.claude/settings.local.json`.

For command guards, run the project installer with `--hooks`. It merges missing handlers into the local settings and preserves existing permissions and other hooks. It stops on invalid JSON, conflicting Eclipse entries or locally disabled hooks. Check `/hooks` in Claude Code. A previous candidate file needs no manual merge. See [updating, VS Code and resuming a guarded task](../../.claude-code/README.md#optional-hooks).

## Gemini CLI

[Client files](../../.gemini-cli/README.md) · [Tests](../../tests/gemini-cli/)

```sh
python3 -B scripts/install.py --host gemini --project "/path/to/project"
```

Use `/commands list`, then `/eclipse-light` or `/eclipse-full`. The [TOML commands](https://geminicli.com/docs/cli/custom-commands/) live in `.gemini/commands/` and the skill in `.gemini/skills/`. A user install uses `~/.gemini/`. If another copy is present under `.agents/skills/`, check which one is active with `/skills list`. Optional project hooks use `--hooks` and `.gemini/settings.json`.

## OpenCode

[Client files](../../.opencode/README.md) · [Tests](../../tests/opencode/)

```sh
python3 -B scripts/install.py --host opencode --project "/path/to/project"
```

Use `/eclipse-light` or `/eclipse-full`. The [Markdown commands](https://opencode.ai/docs/commands/) live in `.opencode/commands/` and the skill in `.opencode/skills/`. A user install uses `~/.config/opencode/` or `$XDG_CONFIG_HOME/opencode/`. Optional project flag `--hooks` installs `.opencode/plugins/eclipse-v6.js`. Close Full tasks explicitly. This adapter has no Stop check.

## Hermes Agent

[Client files](../../.hermes-agent/README.md) · [Tests](../../tests/hermes-agent/)

```sh
python3 -B scripts/install.py --host hermes --user
```

Start Hermes or run `/reload skills`, then `/eclipse-light` or `/eclipse-full`. The [skills](https://hermesagent.com/docs/user-guide/features/skills) live in `$HERMES_HOME/skills/` (default `~/.hermes/skills/`). For project skills use `--project "/path/to/project"` instead of `--user` in a trusted workspace that enables project skills.

The optional plugin requires `--user --hooks`. Review `~/.hermes/plugins/eclipse-v6/` in your profile. Run `hermes plugins enable eclipse-v6`, then start `ECLIPSE_ROOT="$PWD" hermes` **in the intended local project**. Close Full tasks explicitly. Keep this integration off for remote terminals.

## Updates

- Rerun the same installer command with the same options for each client. The installer recognizes [unmodified files](../../scripts/previous-releases.json) from `fa5778f` and `37d5af8` and stops on custom changes. Back up customized files outside client discovery paths. Keep `.loop-v6/`. The updated controller upgrades the journal on first successful access and preserves registered commands and attempts.
- For Codex and Gemini, review the adjacent `*.candidate.json` file when present. Merge the required entries once and verify their absolute paths after a move.
- To uninstall, disable the Eclipse hooks or plugin, remove only the Eclipse entries from client settings and move the installed Eclipse files out of the paths above. The project journal `.loop-v6/` stays local. Keep secrets out of journal IDs and command arguments.
- To test the controller offline, run `python3 -B examples/delivery.py` in the checkout. The expected sequence is `pass → unknown → pass`.

[Installer](../../scripts/install.py) · [Mode definitions](../../scripts/modes.json) · [Client folders](../README.md) · [Example](../../examples/delivery.py) · [Full protocol](../../skills/eclipse-v6/references/full.md) · [Tests](../../tests/)
