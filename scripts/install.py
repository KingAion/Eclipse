"""Install Eclipse in one client. Optional Claude hooks merge into local JSON settings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "eclipse-v6"
PORTS = {
    "codex": ROOT / ".codex",
    "claude": ROOT / ".claude-code",
    "gemini": ROOT / ".gemini-cli",
    "opencode": ROOT / ".opencode",
    "hermes": ROOT / ".hermes-agent",
}


def user_base(client):
    env = client.get("user_env")
    override = os.getenv(env) if env else None
    home = Path(override) if override else Path.home() / client["user"]
    return home / client.get("user_subdir", "")


def package(host, client):
    source = ROOT / "skills" / NAME
    # Keep local notes and build artifacts out of every installed client.
    required = ("SKILL.md", "references/full.md", "scripts/loop.py")
    files = {Path(name): (source / name).read_bytes() for name in required}
    files[Path("LICENSE")] = (ROOT / "LICENSE").read_bytes()
    if host == "codex":
        files[Path("agents/openai.yaml")] = (PORTS[host] / "agents/openai.yaml").read_bytes()
        return files
    files[Path("scripts/bridge.py")] = (ROOT / "scripts/bridge.py").read_bytes()
    files[Path("SKILL.md")] += ("\n" + client["skill_hint"] + "\n").encode()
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


def config(host, events, command):
    definitions = {}
    for event in events:
        hook = {"type": "command", "command": shlex.join(command),
                "timeout": 3000 if host == "gemini" else 3}
        group = {"hooks": [hook]}
        if host == "claude" and event.startswith(("PreTool", "PostTool")):
            group["matcher"] = "^Bash$"
        if host == "claude" and event == "UserPromptExpansion":
            group["matcher"] = "^eclipse-(light|full|v6)$"
        if host == "gemini":
            hook["name"] = "eclipse-v6-" + event.lower()
            if event in ("BeforeTool", "AfterTool"):
                group["matcher"] = "^run_shell_command$"
        definitions[event] = [group]
    return (json.dumps({"hooks": definitions}, ensure_ascii=False, indent=2) + "\n").encode()


def check_path(path, boundary):
    if ".." in path.parts:
        raise ValueError("path outside installation directory")
    for item in (path, *path.parents):
        if item == boundary:
            return
        if item.is_symlink():
            raise ValueError(f"refusing symlink {item}")
    raise ValueError("path outside installation directory")


def replace_checked(path, previous, data, boundary):
    """Replace a verified regular file without exposing a partial write."""
    check_path(path, boundary)
    if not path.is_file() or path.read_bytes() != previous:
        raise ValueError(f"{path} changed during installation, rerun the installer")
    if data == previous:
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(data)
        staged.chmod(path.stat().st_mode & 0o777)
        check_path(path, boundary)
        if path.read_bytes() != previous:
            raise ValueError(f"{path} changed during installation, rerun the installer")
        os.replace(staged, path)


def install_tree(dest, files, boundary, previous_release=None):
    check_path(dest, boundary)
    if dest.exists():
        updates = []
        for relative, expected in files.items():
            f = dest / relative
            check_path(f, boundary)
            current = f.read_bytes() if f.is_file() else None
            if current == expected:
                continue
            # Older installs lack the notice. Validate the whole bundle before adding it.
            if relative == Path("LICENSE") and not f.exists():
                updates.append((f, None, expected))
                continue
            known = (previous_release or {}).get(relative.as_posix())
            if not known or current is None or hashlib.sha256(current).hexdigest() not in known:
                raise ValueError(f"existing file differs, refusing overwrite: {f}")
            updates.append((f, current, expected))
        for path, current, expected in updates:
            if current is None:
                install_file(path, expected, boundary)
            else:
                replace_checked(path, current, expected, boundary)
            print("Updated:", path)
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


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def claude_settings(path, definitions, project):
    """Preflight before touching any installed files. Only append absent handlers."""
    check_path(path, project)
    if not path.exists():
        return None, definitions
    if not path.is_file():
        raise ValueError(f"expected regular settings file: {path}")
    raw = path.read_bytes()
    try:
        settings = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    except ValueError as exc:
        raise ValueError(f"invalid JSON in {path}, hooks not installed: {exc}") from exc
    if not isinstance(settings, dict) or not isinstance(settings.get("hooks", {}), dict):
        raise ValueError(f"expected JSON objects for settings and hooks in {path}")
    if settings.get("disableAllHooks"):
        raise ValueError(f"disableAllHooks is set in {path}, Eclipse hooks not enabled")
    hooks = settings.setdefault("hooks", {})
    changed = False
    for event, (wanted,) in json.loads(definitions)["hooks"].items():
        groups = hooks.setdefault(event, [])
        if not isinstance(groups, list):
            raise ValueError(f"expected an array at hooks.{event} in {path}")
        found = False
        expected = wanted["hooks"][0]
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise ValueError(f"invalid hook group at hooks.{event} in {path}")
            for entry in group["hooks"]:
                if not isinstance(entry, dict):
                    raise ValueError(f"invalid handler at hooks.{event} in {path}")
                command = entry.get("command")
                if not isinstance(command, str) or "/eclipse-v6/scripts/bridge.py" not in command:
                    continue
                if (found or entry != expected or group.get("matcher") != wanted.get("matcher")):
                    raise ValueError(f"conflicting Eclipse handler for {event} in {path}, review it before installing")
                found = True
        if not found:
            groups.append(wanted)
            changed = True
    if not changed:
        return raw, raw
    return raw, (json.dumps(settings, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def mode_files(host, client, base, legacy_prompts=False):
    """Render native commands using shared mode text and the selected client template."""
    modes = json.loads((ROOT / "scripts/modes.json").read_text(encoding="utf-8"))
    filename = {"gemini": "command.toml.in", "opencode": "command.md.in"}.get(host, "SKILL.md.in")
    template = (PORTS[host] / filename).read_text(encoding="utf-8")
    for mode in ("light", "full"):
        name = "eclipse-" + mode
        description = json.dumps(modes[mode]["description"])
        body = modes[mode]["prompt"]
        if mode == "full":
            body += " " + client["full_source"] + " Resolve controller paths from eclipse-v6."
        if host == "gemini":
            prompt = json.dumps(body + "\n\nTask:\n{{args}}")
            content = template.format(description=description, prompt=prompt)
            yield base / "commands" / (name + ".toml"), content.encode()
        elif host == "opencode":
            content = template.format(description=description, body=body)
            yield base / "commands" / (name + ".md"), content.encode()
        else:
            target = base / "skills" / name
            content = template.format(name=name, description=description, body=body)
            yield target / "SKILL.md", content.encode()
            if host == "codex":
                yield target / "agents/openai.yaml", b"policy:\n  allow_implicit_invocation: false\n"
                if legacy_prompts:
                    prompt = f"---\ndescription: {description}\n---\n\n{modes[mode]['prompt']}\n"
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
    port = PORTS[host]
    client = json.loads((port / "client.json").read_text(encoding="utf-8"))
    for key in ("project", "user", "user_subdir"):
        if key in client and (not client[key] or Path(client[key]).name != client[key]
                              or client[key] in (".", "..")):
            raise ValueError(f"invalid {key} directory in {port.name}/client.json")
    base = project / client["project"] if project else user_base(client).expanduser().absolute()
    boundary = project or base.parent
    dest = base / "skills" / NAME
    if host == "gemini":
        shared = (project or Path.home()) / ".agents/skills" / NAME / "SKILL.md"
        if shared.is_file():
            print("Gemini can prefer the existing .agents skill. Check /skills list before use.",
                  file=sys.stderr)
    shortcuts = list(mode_files(host, client, base, args.legacy_prompts))
    for path, data in shortcuts:
        check_path(path, boundary)
        if path.exists() and (not path.is_file() or path.read_bytes() != data):
            raise ValueError(f"existing shortcut differs, refusing overwrite: {path}")
    if args.hooks and host != "hermes":
        command = [str(Path(sys.executable).absolute()), "-I", "-B"]
        scripts = dest / "scripts"
        if host == "codex":
            command += [str(scripts / "loop.py"), "--root", str(project), "hook"]
        else:
            command += [str(scripts / "bridge.py"), host, str(project)]
        if host == "claude":
            hooks = client["hooks"]
            settings_path = project / hooks["file"]
            original, merged = claude_settings(
                settings_path, config(host, hooks["events"], command), project)
    releases = json.loads((ROOT / "scripts/previous-releases.json").read_text(encoding="utf-8"))
    install_tree(dest, package(host, client), boundary, {**releases["common"], **releases[host]})
    for path, data in shortcuts:
        install_file(path, data, boundary)
    print("Eclipse:", dest)
    print("Modes:", "$eclipse-light, $eclipse-full" if host == "codex" else "/eclipse-light, /eclipse-full")
    if not args.hooks:
        return
    if host == "hermes":
        source = port / "plugins" / NAME
        files = {Path(f): (source / f).read_bytes() for f in ("plugin.yaml", "__init__.py")}
        install_tree(base / "plugins" / NAME, files, boundary)
        print("Review the plugin, then run hermes plugins enable eclipse-v6.")
        print('Start Hermes with ECLIPSE_ROOT="$PWD" in the intended local project.')
        return
    if host == "claude":
        if original is None:
            install_file(settings_path, merged, project)
        else:
            replace_checked(settings_path, original, merged, project)
        print("Claude hooks configured:", settings_path, "Review /hooks in Claude Code.")
        return
    if host == "opencode":
        script = (port / "eclipse-v6.js.in").read_text(encoding="utf-8")
        script = script.replace("/* ECLIPSE_ARGV */ null", json.dumps(command))
        path = base / "plugins" / (NAME + ".js")
        install_file(path, script.encode(), project)
        print("Local plugin:", path)
        return
    hooks = client["hooks"]
    path = project / hooks["file"]
    data = config(host, hooks["events"], command)
    check_path(path.parent, project)
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.read_bytes() != data)):
        path = path.with_name(hooks["candidate"])
        print("Existing settings preserved. Review and merge candidate manually.")
    install_file(path, data, project)
    print("Hook definitions:", path, "Review before use.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--host", choices=list(PORTS), default="codex", help="target client (default: codex)")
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
