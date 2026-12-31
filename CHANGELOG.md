# Eclipse changelog

[Home](README.md) · [Русский](Docs/ru/CHANGELOG.md) · [Update Eclipse](Docs/en/INSTALL.md)

## 2026-12-31

### Fixed

- [Command guards](Docs/en/v6.md#command-guards) survive `Stop`, Light and a new task in the same project and session. A new task can reuse a fact name without granting permission for an earlier command. The first allowed attempt still consumes `--once`.
- The [Claude Code installer](.claude-code/README.md#optional-hooks) merges missing hooks into existing local settings, preserving other handlers and permissions. Invalid or conflicting settings stop the installation.
- In VS Code, Eclipse recognizes Claude's parsed slash commands and handles leading editor tags or a file path on its own line.

### Added

- Eclipse now ships under the [MIT License](LICENSE). Rerun the installer with the same options to add `skills/eclipse-v6/LICENSE` to an existing installation.
- [Claude Code](.claude-code/), [Gemini CLI](.gemini-cli/), [OpenCode](.opencode/) and [Hermes Agent](.hermes-agent/) join [Codex](.codex/). Each client has [Light and Full shortcuts](README.md#commands).
- `guards` lists registered conditions. `--scope` lets you inspect and update evidence from a previous task without reopening it.
- [English and Russian guides](Docs/) cover setup, client files and offline checks.

### Changed

- Both READMEs now switch logos with the display theme and include a localized cover. The [brand files](Docs/assets/) include both logos, the icon and the social preview.
- Client source folders now start with a dot. Installer options and installed paths stay the same. For direct Codex launches use `node .codex/eclipse.js` or `node scripts/eclipse.js` from the checkout.
- To update an existing installation, repeat the original install command with the same options. Keep `.loop-v6/` so the controller can migrate the journal and attempt records.

## 2026-12-30

### Added

- Eclipse v6 for Codex introduced `$eclipse-v6`, the local evidence controller, project and profile installation, a [delivery example](examples/delivery.py) and [offline tests](tests/).
