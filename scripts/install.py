"""Install Eclipse into one host. No package downloads or changes to existing configs."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "eclipse-v6"
META = {"codex": ".agents", "claude": ".claude", "gemini": ".gemini",
        "opencode": ".opencode", "hermes": ".hermes"}
SETTINGS = {
    "codex": (".codex", "hooks.json", "hooks.loop-v6.candidate.json"),
    "claude": (".claude", "settings.local.json", "settings.eclipse-v6.candidate.json"),
    "gemini": (".gemini", "settings.json", "settings.eclipse-v6.candidate.json"),
}
EVENTS = {
    "codex": ("UserPromptSubmit", "PreToolUse", "PostToolUse", "PreCompact", "PostCompact",
              "PostModelRequest", "Stop", "SessionEnd"),
    "claude": ("UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure",
               "PreCompact", "PostCompact", "Stop", "SessionEnd"),
    "gemini": ("BeforeAgent", "BeforeTool", "AfterTool", "PreCompress", "AfterAgent", "SessionEnd"),
}
HINTS = {
    "claude": "Claude Code. Resolve supporting files under ${CLAUDE_SKILL_DIR}.",
    "gemini": "Gemini CLI. Use the activated skill's base directory for supporting files.",
    "opencode": "OpenCode. Resolve supporting files relative to the base directory returned by the skill tool.",
    "hermes": "Hermes. Read references/full.md via skill_view. Local skill directory: ${HERMES_SKILL_DIR}.",
}


def user_base(host):
    home = Path.home()
    if host == "codex":
        return Path(os.getenv("CODEX_HOME") or home / ".codex")
    if host == "claude":
        return Path(os.getenv("CLAUDE_CONFIG_DIR") or home / ".claude")
    if host == "opencode":
        return Path(os.getenv("XDG_CONFIG_HOME") or home / ".config") / "opencode"
    if host == "hermes":
        return Path(os.getenv("HERMES_HOME") or home / ".hermes")
    return home / META[host]


def package(host):
    source = ROOT / "skills" / NAME
    files = {f.relative_to(source): f.read_bytes() for f in source.rglob("*")
             if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc"}
    if host == "codex":
        return files
    files.pop(Path("agents/openai.yaml"), None)
    files[Path("scripts/bridge.py")] = (ROOT / "adapters/bridge.py").read_bytes()
    files[Path("SKILL.md")] += ("\n" + HINTS[host] + "\n").encode()
    full = Path("references/full.md")
    protocol = files[full].decode()
    lookup = "Use CODEX_THREAD_ID or `--session <unique-id>` before commands."
    if lookup not in protocol:
        raise ValueError("unexpected source protocol")
    protocol = protocol.replace(
        lookup,
        "Use the `--session` value from the Eclipse hook before each subcommand. "
        "Without it, choose one unique ID for `--session` and use manual checks only.",
    )
    protocol = protocol.replace("trusted Codex hooks only", "trusted, linked shell hooks only")
    protocol = protocol.replace("the exact Bash command", "the exact shell command")
    if host in ("hermes", "opencode"):
        protocol += ("\nClose explicitly. There is no automatic Stop check here. "
                     "Treat shell checks as advisory and verify each tool result.\n")
    if host == "hermes":
        protocol += ("\nWith the Hermes plugin, work only in the selected local ECLIPSE_ROOT. "
                     "Skip local automation for a remote terminal or a different project.\n")
    files[full] = protocol.encode()
    return files


def config(host, command):
    definitions = {}
    for event in EVENTS[host]:
        hook = {"type": "command", "command": shlex.join(command),
                "timeout": 3000 if host == "gemini" else 3}
        group = {"hooks": [hook]}
        if host == "claude" and event.startswith(("PreTool", "PostTool")):
            group["matcher"] = "^Bash$"
        if host == "gemini":
            hook["name"] = "eclipse-v6-" + event.lower()
            if event in ("BeforeTool", "AfterTool"):
                group["matcher"] = "^run_shell_command$"
        definitions[event] = [group]
    return (json.dumps({"hooks": definitions}, ensure_ascii=False, indent=2) + "\n").encode()


def check_path(path, boundary):
    for item in (path, *path.parents):
        if item == boundary:
            return
        if item.is_symlink():
            raise ValueError(f"refusing symlink {item}")
    raise ValueError("path outside installation directory")


def install_tree(dest, files, boundary):
    check_path(dest, boundary)
    if dest.exists():
        for relative, expected in files.items():
            f = dest / relative
            check_path(f, boundary)
            if not f.is_file() or f.read_bytes() != expected:
                raise ValueError(f"existing files differ in {dest}, refusing overwrite")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / "bundle"
        for relative, data in files.items():
            f = staged / relative
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        staged.rename(dest)


def install_file(path, data, boundary):
    check_path(path, boundary)
    if path.exists():
        if not path.is_file() or path.read_bytes() != data:
            raise ValueError(f"existing file differs, refusing overwrite: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(data)


def mode_files(host, base, legacy_prompts=False):
    """Render client-native, per-request shortcuts from a single pair of prompts."""
    modes = json.loads((ROOT / "scripts/modes.json").read_text(encoding="utf-8"))
    full_source = {
        "codex": "Use ../eclipse-v6/references/full.md relative to this skill.",
        "claude": "Use ${CLAUDE_SKILL_DIR}/../eclipse-v6/references/full.md.",
        "hermes": "Use skill_view(name='eclipse-v6', path='references/full.md').",
        "gemini": "Activate the eclipse-v6 skill and read references/full.md from its directory.",
        "opencode": "Load eclipse-v6 with the skill tool, then read references/full.md from its directory.",
    }
    for mode in ("light", "full"):
        name = "eclipse-" + mode
        desc = modes[mode]["description"]
        body = modes[mode]["prompt"]
        if mode == "full":
            body += " " + full_source[host] + " Resolve controller paths from eclipse-v6."
        header = f"---\nname: {name}\ndescription: {json.dumps(desc)}\n"
        if host == "gemini":
            prompt = body + "\n\nTask:\n{{args}}"
            command = f"description = {json.dumps(desc)}\nprompt = {json.dumps(prompt)}\n"
            yield base / "commands" / (name + ".toml"), command.encode()
        elif host == "opencode":
            command = f"---\ndescription: {json.dumps(desc)}\n---\n\n{body}\n\nTask:\n$ARGUMENTS\n"
            yield base / "commands" / (name + ".md"), command.encode()
        else:
            target = base / "skills" / name
            if host == "claude":
                header += "disable-model-invocation: true\n"
                body += "\n\nTask:\n$ARGUMENTS"
            yield target / "SKILL.md", (header + "---\n\n" + body + "\n").encode()
            if host == "codex":
                yield target / "agents/openai.yaml", b"policy:\n  allow_implicit_invocation: false\n"
                if legacy_prompts:
                    prompt = f"---\ndescription: {json.dumps(desc)}\n---\n\n{modes[mode]['prompt']}\n"
                    if mode == "full":
                        prompt += "Use the installed eclipse-v6 skill and its references/full.md.\n"
                    prompt += "\nTask:\n$ARGUMENTS\n"
                    yield base / "prompts" / (name + ".md"), prompt.encode()


def install(args):
    host = args.host
    if args.legacy_prompts and not (host == "codex" and args.user):
        raise ValueError("--legacy-prompts requires --host codex --user")
    if args.hooks and host == "hermes" and not args.user:
        raise ValueError("Hermes registers plugins in the profile. Use --host hermes --user --hooks.")
    if args.hooks and host != "hermes" and args.user:
        raise ValueError("hooks require --project for this host")
    project = args.project.resolve(strict=True) if args.project else None
    if project and not project.is_dir():
        raise ValueError("not a project directory")
    base = project / META[host] if project else user_base(host).expanduser().absolute()
    boundary = project or base.parent
    dest = base / "skills" / NAME
    if host == "gemini":
        shared = (project or Path.home()) / ".agents/skills" / NAME / "SKILL.md"
        if shared.is_file():
            print("Gemini can prefer the existing .agents skill. Check /skills list before use.",
                  file=sys.stderr)
    shortcuts = list(mode_files(host, base, args.legacy_prompts))
    for path, data in shortcuts:
        check_path(path, boundary)
        if path.exists() and (not path.is_file() or path.read_bytes() != data):
            raise ValueError(f"existing shortcut differs, refusing overwrite: {path}")
    install_tree(dest, package(host), boundary)
    for path, data in shortcuts:
        install_file(path, data, boundary)
    print("Eclipse:", dest)
    print("Modes:", "$eclipse-light, $eclipse-full" if host == "codex" else "/eclipse-light, /eclipse-full")
    if not args.hooks:
        return
    if host == "hermes":
        source = ROOT / "adapters/hermes"
        files = {Path(f): (source / f).read_bytes() for f in ("plugin.yaml", "__init__.py")}
        install_tree(base / "plugins" / NAME, files, boundary)
        print("Review the plugin, then run hermes plugins enable eclipse-v6.")
        print('Start Hermes with ECLIPSE_ROOT="$PWD" in the intended local project.')
        return
    command = [str(Path(sys.executable).absolute()), "-I", "-B"]
    scripts = dest / "scripts"
    if host == "codex":
        command += [str(scripts / "loop.py"), "--root", str(project), "hook"]
    else:
        command += [str(scripts / "bridge.py"), host, str(project)]
    if host == "opencode":
        script = (ROOT / "adapters/opencode.js").read_text(encoding="utf-8")
        script = script.replace("/* ECLIPSE_ARGV */ null", json.dumps(command))
        path = base / "plugins" / (NAME + ".js")
        install_file(path, script.encode(), project)
        print("Local plugin:", path)
        return
    folder, filename, candidate = SETTINGS[host]
    path = project / folder / filename
    data = config(host, command)
    check_path(path.parent, project)
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.read_bytes() != data)):
        path = path.with_name(candidate)
        print("Existing settings preserved. Review and merge candidate manually.")
    install_file(path, data, project)
    print("Hook definitions:", path, "Review before use.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--host", choices=list(META), default="codex", help="target client (default: codex)")
    scope = cli.add_mutually_exclusive_group(required=True)
    scope.add_argument("--project", type=Path)
    scope.add_argument("--user", action="store_true")
    cli.add_argument("--hooks", action="store_true", help="add host-specific, optional event handlers")
    cli.add_argument("--legacy-prompts", action="store_true",
                     help="also install /prompts:eclipse-* for older Codex clients (user scope only)")
    try:
        install(cli.parse_args())
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
