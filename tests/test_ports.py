"""Offline contract tests. All installs, journals and hooks live in temporary homes."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
NAME = "eclipse-v6"
HOSTS = {"codex": ".agents", "claude": ".claude", "gemini": ".gemini",
         "opencode": ".opencode", "hermes": ".hermes"}
SETTINGS = {"claude": ".claude/settings.local.json", "gemini": ".gemini/settings.json"}
COMMAND = "echo sample"


class Ports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = self.home / "project with space's"
        self.root.mkdir()
        self.env = dict(PATH=os.environ["PATH"], HOME=str(self.home),
                        LANG="en_US.UTF-8", PYTHONDONTWRITEBYTECODE="1")

    def run_cli(self, *args, event=None, fail=False):
        result = subprocess.run(list(map(str, args)), text=True, capture_output=True,
                                input=None if event is None else json.dumps(event), cwd=self.root,
                                env=self.env, timeout=12)
        self.assertEqual(result.returncode == 0, not fail, result.stderr + result.stdout)
        return result.stdout.strip()

    def install(self, host, user=False, hooks=False, fail=False):
        args = ["--user"] if user else ["--project", "."]
        if hooks:
            args.append("--hooks")
        self.run_cli(sys.executable, "-I", "-B", ROOT / "scripts/install.py",
                     "--host", host, *args, fail=fail)
        if user:
            path = {"codex": ".codex", "opencode": ".config/opencode"}.get(host, HOSTS[host])
            return self.home / path / "skills" / NAME
        return self.root / HOSTS[host] / "skills" / NAME

    def loop(self, dest, sid, *args):
        return json.loads(self.run_cli(sys.executable, "-I", "-B", dest / "scripts/loop.py",
                                       "--session", sid, *args))

    def event(self, host, name, **values):
        settings = json.loads((self.root / SETTINGS[host]).read_text())
        handlers = [(group, hook) for group in settings["hooks"][name] for hook in group["hooks"]
                    if "eclipse-v6/scripts/bridge.py" in hook.get("command", "")]
        self.assertEqual(len(handlers), 1)
        group, hook = handlers[0]
        self.assertEqual(hook["timeout"], 3 if host == "claude" else 3000)
        if group.get("matcher"):
            self.assertRegex(values.get("tool_name") or values["command_name"], group["matcher"])
        payload = dict(hook_event_name=name, session_id="shared-id")
        payload.update(values)
        return json.loads(self.run_cli(*shlex.split(hook["command"]), event=payload))

    def session(self, context):
        match = re.search(r"--session ([a-z0-9-]+)", context)
        self.assertIsNotNone(match, context)
        return match[1]

    def test_project_and_user_install_every_host(self):
        for host in HOSTS:
            for user in [False, True]:
                with self.subTest(host=host, user=user):
                    dest = self.install(host, user=user)
                    self.assertEqual((dest / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
                    self.install(host, user=user)
                    self.assertIn("name: eclipse-v6", (dest / "SKILL.md").read_text())
                    self.assertTrue((dest / "references/full.md").is_file())
                    self.assertEqual((dest / "agents/openai.yaml").exists(), host == "codex")
                    self.assertEqual((dest / "scripts/bridge.py").is_file(), host != "codex")
                    if host != "codex":
                        self.assertNotIn("CODEX_THREAD_ID", (dest / "references/full.md").read_text())
                    self.assertEqual((dest / "scripts/loop.py").read_bytes(),
                                     (ROOT / "skills" / NAME / "scripts/loop.py").read_bytes())

    def test_license_upgrade_only_adds_the_missing_notice(self):
        dest = self.install("claude", hooks=True)
        notice = dest / "LICENSE"
        notice.rename(self.home / "original")

        def snapshot():
            return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in self.root.rglob("*") if p.is_file() and p != notice}

        before = snapshot()
        self.install("claude", hooks=True)
        self.assertEqual(notice.read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertEqual(snapshot(), before)
        notice.write_text("custom license")
        self.install("claude", hooks=True, fail=True)
        self.assertEqual(notice.read_text(), "custom license")
        notice.rename(self.home / "custom")
        notice.symlink_to(self.home / "original")
        self.install("claude", hooks=True, fail=True)
        self.assertTrue(notice.is_symlink())
        self.assertEqual(snapshot(), before)

    def test_missing_license_does_not_hide_custom_or_incomplete_install(self):
        dest = self.install("codex")
        notice = dest / "LICENSE"
        notice.rename(self.home / "original")
        skill = dest / "SKILL.md"
        skill.write_text("custom skill")
        self.install("codex", fail=True)
        self.assertFalse(notice.exists())
        self.assertEqual(skill.read_text(), "custom skill")
        skill.rename(self.home / "custom")
        self.install("codex", fail=True)
        self.assertFalse(notice.exists())

    def test_manual_full_rechecks_changes_on_every_port(self):
        source = self.root / "receipt.json"
        for host in HOSTS:
            with self.subTest(host=host):
                dest = self.install(host)
                def command(*args):
                    return self.loop(dest, host, *args)
                source.write_text('{"qty":5}')
                command("begin", "approved")
                command("fact", "qty", "pass", "receipt.qty", "--source", "receipt.json",
                        "--pointer", "/qty", "--expect-json", "5")
                command("fact", "backup", "unknown", "pending")
                command("link", "approved", "any", "qty", "backup")
                self.assertEqual(command("show")["goals"]["approved"], "pass")
                source.write_text('{"qty":0}')
                self.assertEqual(command("show")["goals"]["approved"], "unknown")
                command("fact", "backup", "pass", "accepted")
                self.assertEqual(command("close", "verified")["status"], "verified")

    def test_json_hooks_isolate_sessions_retry_once_and_recover(self):
        keys = set()
        for host, prompt, before, tool, compact, stop in (
            ("claude", "UserPromptSubmit", "PreToolUse", "Bash", "PreCompact", "Stop"),
            ("gemini", "BeforeAgent", "BeforeTool", "run_shell_command", "PreCompress", "AfterAgent")
        ):
            with self.subTest(host=host):
                dest = self.install(host, hooks=True)
                self.install(host, hooks=True)
                self.assertFalse(list((self.root / HOSTS[host]).glob("*candidate*")))
                prefix = "/eclipse-v6 " if host == "claude" else ""
                signal = self.event(host, prompt, prompt=prefix + "Loop Full. Amend the limit.")
                note = signal["hookSpecificOutput"]["additionalContext"]
                self.assertIn("recheck affected", note)
                sid = self.session(note)
                keys.add(sid)
                self.loop(dest, sid, "begin", "go")
                self.loop(dest, sid, "fact", "go", "unknown", "pending")
                self.loop(dest, sid, "guard", "go", COMMAND, "--once")
                def try_call(cmd):
                    answer = self.event(host, before, tool_name=tool, tool_input={"command": cmd})
                    return answer.get("decision") or answer.get("hookSpecificOutput", {}).get("permissionDecision")
                self.assertEqual(try_call(COMMAND), "deny")
                self.assertIsNone(try_call(COMMAND + "x"))
                self.loop(dest, sid, "fact", "go", "pass", "ready")
                self.assertIsNone(try_call(COMMAND))
                self.assertEqual(try_call(COMMAND), "deny")
                self.event(host, compact)
                resumed = self.event(host, prompt, prompt="resume")
                self.assertIn("base ", resumed["hookSpecificOutput"]["additionalContext"])
                self.assertEqual(self.session(resumed["hookSpecificOutput"]["additionalContext"]), sid)
                step = self.event(host, stop)
                self.assertEqual(step["decision"], "block" if host == "claude" else "deny")
                self.assertNotIn("decision", self.event(host, stop, stop_hook_active=True))
        self.assertEqual(len(keys), 2)

    def test_failures_and_unregistered_tools(self):
        for host, prompt, tool, done in [
            ("claude", "UserPromptSubmit", "Bash", "PostToolUseFailure"),
            ("gemini", "BeforeAgent", "run_shell_command", "AfterTool"),
        ]:
            with self.subTest(host=host):
                dest = self.install(host, hooks=True)
                signal = self.event(host, prompt, prompt="Loop Full. Check this.")
                sid = self.session(signal["hookSpecificOutput"]["additionalContext"])
                self.loop(dest, sid, "begin", "go")
                self.loop(dest, sid, "fact", "go", "pass", "confirmed")
                self.loop(dest, sid, "guard", "go", COMMAND)
                self.loop(dest, sid, "close", "verified")
                result = self.event(host, done, tool_name=tool, tool_input={"command": COMMAND},
                                    tool_response={"exitCode": 12})
                self.assertIn("command failed", result["hookSpecificOutput"]["additionalContext"])
                self.assertEqual(self.loop(dest, sid, "show")["status"], "open")
                state = (self.root / ".loop-v6" / (sid + ".json")).read_text()
                self.assertNotIn(COMMAND, state)
                self.assertNotIn("shared-id", state)
                self.assertNotIn("Check this.", state)

    def test_malformed_session_is_never_used_as_path(self):
        dest = self.install("claude", hooks=True)
        path = dest / "scripts/bridge.py"
        def fire(sid):
            event = dict(session_id=sid, hook_event_name="UserPromptSubmit",
                         prompt="/eclipse-v6 Loop Full")
            return json.loads(self.run_cli(sys.executable, "-I", "-B", path, "claude",
                                           self.root, event=event))
        for missing in ("", None, 123):
            self.assertEqual(fire(missing), {})
        sid = self.session(fire("../../another/session")["hookSpecificOutput"]["additionalContext"])
        self.assertRegex(sid, "^claude-[a-f0-9]{24}$")
        self.loop(dest, sid, "begin", "go")
        self.assertTrue((self.root / ".loop-v6" / (sid + ".json")).is_file())

    def test_plugin_conflict_and_reinstall(self):
        self.install("opencode", hooks=True)
        path = self.root / ".opencode/plugins/eclipse-v6.js"
        initial = path.read_bytes()
        self.install("opencode", hooks=True)
        self.assertEqual(path.read_bytes(), initial)
        path.write_text("custom")
        self.install("opencode", hooks=True, fail=True)
        self.assertEqual(path.read_text(), "custom")

    def test_existing_settings_preserve_other_handlers_and_install_once(self):
        for host, rel in SETTINGS.items():
            f = self.root / rel
            f.parent.mkdir()
            group = {"matcher": "Bash", "hooks": [{"type": "command", "command": "echo user"}]}
            original = {"permissions": {"deny": ["Read(.env)"]}, "hooks": {"PreToolUse": [group]}}
            existing = json.dumps(original)
            f.write_text(existing)
            f.chmod(0o600)
            self.install(host, hooks=True)
            first = f.read_bytes()
            self.install(host, hooks=True)
            self.assertEqual(f.read_bytes(), first)
            extra = f.parent / "settings.eclipse-v6.candidate.json"
            if host == "claude":
                merged = json.loads(first)
                self.assertEqual(merged["permissions"], original["permissions"])
                self.assertEqual(merged["hooks"]["PreToolUse"][0], group)
                self.assertEqual(len(merged["hooks"]["PreToolUse"]), 2)
                self.assertEqual(f.stat().st_mode & 0o777, 0o600)
                self.assertFalse(extra.exists())
                self.event(host, "PreToolUse", tool_name="Bash", tool_input={"command": COMMAND})
            else:
                self.assertEqual(f.read_text(), existing)
                self.assertIn("hooks", json.loads(extra.read_text()))

    def test_reject_unsupported_scopes_and_symlinks(self):
        self.install("hermes", hooks=True, fail=True)
        for host in ("gemini", "opencode", "claude", "codex"):
            self.install(host, user=True, hooks=True, fail=True)
        for host, folder in HOSTS.items():
            (self.root / folder).symlink_to(self.home, target_is_directory=True)
            self.install(host, fail=True)
        self.assertFalse((self.home / "skills").exists())

    def test_hermes_native_plugin(self):
        self.env["HERMES_HOME"] = str(self.home / "profile")
        self.install("hermes", user=True, hooks=True)
        location = self.home / "profile/plugins" / NAME
        dest = self.home / "profile/skills" / NAME
        callbacks = {}
        class Context:
            def register_hook(self, event, callback):
                callbacks[event] = callback
        spec = importlib.util.spec_from_file_location("hermes_eclipse", location / "__init__.py")
        plugin = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(plugin)
        plugin.register(Context())
        self.assertEqual(set(callbacks), {"pre_llm_call", "pre_tool_call", "post_tool_call"})
        with patch.dict(os.environ, self.env, clear=True):
            def ask(message="/eclipse-full Test"):
                return callbacks["pre_llm_call"](session_id="agent-1", user_message=message)
            self.assertIsNone(ask())
            os.environ["ECLIPSE_ROOT"] = str(self.root)
            self.assertIn("Eclipse Light", ask("/eclipse-light Test")["context"])
            sid = self.session(ask()["context"])
            self.loop(dest, sid, "begin", "go")
            self.loop(dest, sid, "fact", "go", "fail", "not.ready")
            self.loop(dest, sid, "guard", "go", COMMAND)
            args = dict(tool_name="terminal", args={"command": COMMAND})
            self.assertIsNone(callbacks["pre_tool_call"](**args, task_id="other"))
            self.assertIsNone(callbacks["pre_tool_call"](**args, session_id="agent-2"))
            refusal = callbacks["pre_tool_call"](**args, session_id="agent-1")
            self.assertEqual(refusal["action"], "block")
            self.loop(dest, sid, "fact", "go", "pass", "now.ready")
            self.assertIsNone(callbacks["pre_tool_call"](**args, session_id="agent-1"))
            callbacks["post_tool_call"](**args, session_id="agent-1", result='{"exit_code":1}')
            state = json.loads((self.root / ".loop-v6" / (sid + ".json")).read_text())
            self.assertEqual(next(iter(state["calls"].values()))["exit"], 1)

    @unittest.skipUnless(shutil.which("node"), "requires Node to load the OpenCode plugin")
    def test_opencode_native_plugin(self):
        dest = self.install("opencode", hooks=True)
        path = self.root / ".opencode/plugins/eclipse-v6.js"
        self.run_cli("node", ROOT / "tests/opencode/plugin.mjs", path, sys.executable,
                     dest / "scripts/loop.py")

    def test_native_mode_shortcuts_in_both_scopes(self):
        modes = json.loads((ROOT / "scripts/modes.json").read_text())
        self.assertEqual(set(modes), {"light", "full"})
        for host in HOSTS:
            for user in (False, True):
                with self.subTest(host=host, user=user):
                    dest = self.install(host, user=user)
                    base = dest.parent.parent
                    for mode, template in modes.items():
                        name = "eclipse-" + mode
                        if host == "gemini":
                            raw = (base / "commands" / (name + ".toml")).read_text()
                            if sys.version_info >= (3, 11):
                                import tomllib
                                data = tomllib.loads(raw)
                            else:
                                data = {k: json.loads(v) for k, v in
                                        (line.split(" = ", 1) for line in raw.splitlines())}
                            self.assertEqual(data["description"], template["description"])
                            body = data["prompt"]
                            self.assertEqual(body.count("{{args}}"), 1)
                        else:
                            folder = dest.parent / name
                            path = (base / "commands" / (name + ".md") if host == "opencode"
                                    else folder / "SKILL.md")
                            _, header, body = path.read_text().split("---", 2)
                            if host != "opencode":
                                self.assertIn("name: " + name, header)
                            if host == "claude":
                                self.assertIn("disable-model-invocation: true", header)
                            if host == "codex":
                                policy = (folder / "agents/openai.yaml").read_text()
                                self.assertIn("allow_implicit_invocation: false", policy)
                            self.assertEqual(body.count("$ARGUMENTS"), int(host in ("opencode", "claude")))
                        self.assertTrue(body.strip().startswith(template["prompt"]))
                        self.assertEqual("references/full.md" in body, mode == "full")
                        self.assertEqual("eclipse-v6" in body, mode == "full")
                    self.assertFalse((base / "prompts").exists())

    def test_legacy_prompts_require_codex_user_install(self):
        cli = [sys.executable, "-B", ROOT / "scripts/install.py", "--legacy-prompts"]
        self.run_cli(*cli, "--project", ".", fail=True)
        self.run_cli(*cli, "--host", "claude", "--user", fail=True)
        self.run_cli(*cli, "--user")
        for mode in ("light", "full"):
            path = self.home / ".codex/prompts" / ("eclipse-" + mode + ".md")
            prompt = path.read_text().split("---", 2)[2].strip()
            self.assertTrue(prompt.startswith("Loop " + mode.title()))
            self.assertEqual(prompt.count("$ARGUMENTS"), 1)

    def test_shortcut_conflicts_cannot_overwrite_or_partially_install(self):
        for host, meta in HOSTS.items():
            with self.subTest(host=host):
                folder = self.root / meta
                rel = {"gemini": "commands/eclipse-full.toml",
                       "opencode": "commands/eclipse-full.md"}.get(host, "skills/eclipse-full/SKILL.md")
                existing = folder / rel
                existing.parent.mkdir(parents=True)
                existing.write_text("custom")
                self.install(host, fail=True)
                self.assertEqual(existing.read_text(), "custom")
                self.assertFalse((folder / "skills" / NAME).exists())
                self.assertFalse(any(folder.rglob("eclipse-light*")))

    def test_light_preserves_full_guards_and_recovery(self):
        for host, prompt, stop, before, tool in (
            ("claude", "UserPromptSubmit", "Stop", "PreToolUse", "Bash"),
            ("gemini", "BeforeAgent", "AfterAgent", "BeforeTool", "run_shell_command"),
        ):
            with self.subTest(host=host):
                dest = self.install(host, hooks=True)
                def ask(text):
                    answer = self.event(host, prompt, prompt=text)
                    return answer.get("hookSpecificOutput", {}).get("additionalContext", "")
                self.assertEqual(ask("Explain /eclipse-full"), "")
                self.assertEqual(ask("/eclipse-fullish example"), "")
                self.assertNotIn("--session", ask("/eclipse-light Check once"))
                sid = self.session(ask("/eclipse-full Check delivery"))
                self.loop(dest, sid, "begin", "go")
                self.loop(dest, sid, "fact", "go", "unknown", "pending")
                self.loop(dest, sid, "guard", "go", COMMAND)
                self.assertIn("pending", ask("Loop Light. Quick question"))
                denied = self.event(host, before, tool_name=tool, tool_input={"command": COMMAND})
                self.assertEqual(denied.get("decision") or
                                 denied["hookSpecificOutput"]["permissionDecision"], "deny")
                self.assertEqual(self.event(host, stop), {})
                note = ask("/eclipse-full Resume")
                self.assertIn("base ", note)
                self.assertEqual(self.session(note), sid)
                result = self.event(host, stop)
                self.assertEqual(result["decision"], "block" if host == "claude" else "deny")

    @unittest.skipUnless(shutil.which("node"), "requires Node to test the terminal entry")
    def test_codex_terminal_shortcuts_forward_one_literal_prompt(self):
        # A local executable stand-in captures arguments. No model or credentials.
        stub = self.home / "codex"
        stub.write_text("#!/bin/sh\nprintf '%s\\n' \"$#\" \"$1\" \"$2\"\n")
        stub.chmod(0o700)
        self.env["PATH"] = str(self.home) + os.pathsep + self.env["PATH"]
        task = 'Confirm "Friday" $(touch unexpected) --help'
        for launcher in ("scripts/eclipse.js", ".codex/eclipse.js"):
            cli = ["node", ROOT / launcher]
            for mode in ("light", "full"):
                out = self.run_cli(*cli, "/eclipse-" + mode, task)
                self.assertEqual(out.splitlines(), ["2", "--", "$eclipse-" + mode + " " + task])
            self.run_cli(*cli, "/eclipse-light", fail=True)
            self.run_cli(*cli, "/eclipse-fullx", task, fail=True)
        self.assertFalse((self.root / "unexpected").exists())

    def test_exact_installed_files_per_client(self):
        cases = sorted((ROOT / "tests").glob("*/install.json"))
        self.assertEqual({json.loads(p.read_text())["host"] for p in cases}, set(HOSTS))
        for case in cases:
            spec = json.loads(case.read_text())
            host = spec["host"]
            self.assertTrue((ROOT / ("." + case.parent.name) / "client.json").is_file())
            for scope in ("project", "user"):
                with self.subTest(client=host, scope=scope):
                    user = scope == "user"
                    base = self.home if user else self.root
                    # Keep project, profile and other clients out of the comparison.
                    def snapshot():
                        return {str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()}
                    before = snapshot()
                    self.install(host, user=user)
                    files = {spec[scope] + "/" + rel for rel in spec["files"]}
                    self.assertEqual(snapshot() - before, files)
                    if scope == spec["hook_scope"]:
                        self.install(host, user=user, hooks=True)
                        self.assertEqual(snapshot() - before, files | set(spec["hooks"]))

    def test_claude_guard_survives_needs_input_stop_and_resume(self):
        dest = self.install("claude", hooks=True)
        def prompt(text):
            event = self.event("claude", "UserPromptSubmit", prompt=text)
            return event.get("hookSpecificOutput", {}).get("additionalContext", "")
        def attempt(command=COMMAND, session="shared-id"):
            result = self.event("claude", "PreToolUse", tool_name="Bash",
                                tool_input={"command": command}, session_id=session)
            return result.get("hookSpecificOutput", {}).get("permissionDecision")
        sid = self.session(prompt("/eclipse-full Check release"))
        self.loop(dest, sid, "begin", "approved")
        self.loop(dest, sid, "fact", "approved", "unknown", "pending")
        self.loop(dest, sid, "guard", "approved", COMMAND, "--once")
        self.loop(dest, sid, "close", "needs_input", "ask.user")
        self.assertEqual(self.event("claude", "Stop"), {})
        self.assertEqual(attempt(), "deny")
        self.assertIsNone(attempt("echo unrelated"))
        self.assertIsNone(attempt(session="another"))
        self.assertEqual(self.event("claude", "Stop"), {})
        self.assertIn("Light", prompt("/eclipse-light Status?"))
        self.assertEqual(attempt(), "deny")
        self.assertEqual(prompt("Approved"), "")
        self.assertEqual(attempt(), "deny")
        self.loop(dest, sid, "resume")
        self.loop(dest, sid, "fact", "approved", "pass", "approval.recorded")
        self.loop(dest, sid, "close", "verified")
        self.assertEqual(self.event("claude", "Stop"), {})
        self.assertIsNone(attempt())
        self.event("claude", "PostToolUse", tool_name="Bash", tool_input={"command": COMMAND},
                   tool_response={"exit_code": 0})
        self.assertEqual(attempt(), "deny")
        state = json.loads((self.root / ".loop-v6" / (sid + ".json")).read_text())
        self.assertEqual(next(iter(state["calls"].values()))["exit"], 0)

    def test_claude_vscode_use_actual_command_with_editor_context(self):
        self.install("claude", hooks=True)
        def submit(text):
            result = self.event("claude", "UserPromptSubmit", prompt=text)
            return result.get("hookSpecificOutput", {}).get("additionalContext", "")
        sid = self.session(submit("/eclipse-full Check"))
        selection = "<ide_selection>line 1\n/eclipse-light\nretry</ide_selection>"
        opened = "<ide_opened_file>/a path/to/file.py</ide_opened_file>"
        for prefix in [selection, opened, opened + "\n" + selection, "/a path/to/file.py"]:
            with self.subTest(prefix=prefix):
                note = submit(prefix + "\n/eclipse-full Amend")
                self.assertEqual(self.session(note), sid)
                self.assertNotIn("prior effect", note)
                self.assertIn("recheck affected", note)
        for text in [selection, opened + "\nExplain /eclipse-full", "~~~\n/eclipse-full\n~~~",
                     "Example:\n/eclipse-full", "<ide_selection>\n/eclipse-full",
                     "Please explain /eclipse-light", "quoted /eclipse-full"]:
            self.assertEqual(submit(text), "")

    def test_claude_expansion_uses_command_metadata(self):
        self.install("claude", hooks=True)
        def expand(name, args):
            event = self.event("claude", "UserPromptExpansion", expansion_type="slash_command",
                               command_name=name, command_args=args,
                               prompt="arbitrary selection containing /eclipse-light\nmore text")
            out = event["hookSpecificOutput"]
            self.assertEqual(out["hookEventName"], "UserPromptExpansion")
            return out["additionalContext"]
        full = expand("eclipse-full", "Amend the limit")
        self.assertIn("recheck affected", full)
        self.assertEqual(self.session(full), self.session(expand("eclipse-v6", "Loop Full check")))
        self.assertNotIn("--session", expand("eclipse-light", "Quick check"))
        self.assertEqual(self.event("claude", "UserPromptExpansion", expansion_type="mcp_prompt",
                                    command_name="eclipse-full", command_args="check"), {})

    def test_claude_correlated_submit_and_expansion(self):
        self.install("claude", hooks=True)
        scratch = self.home / "scratch"
        scratch.mkdir()
        self.env["TMPDIR"] = str(scratch)
        common = dict(prompt_id="one")
        submit = self.event("claude", "UserPromptSubmit", prompt="/eclipse-full Test", **common)
        self.assertIn("--session", submit["hookSpecificOutput"]["additionalContext"])
        self.assertEqual([f.stat().st_size for f in scratch.iterdir()], [0])
        expansion = dict(expansion_type="slash_command", command_name="eclipse-full", command_args="Test")
        self.assertEqual(self.event("claude", "UserPromptExpansion", **expansion, **common), {})
        self.assertFalse((self.root / ".loop-v6").exists())
        self.assertFalse(list(scratch.iterdir()))
        common["prompt_id"] = "two"
        result = self.event("claude", "UserPromptExpansion", **expansion, **common)
        self.assertIn("--session", result["hookSpecificOutput"]["additionalContext"])

    def test_claude_invalid_settings_do_not_install_partial_hooks(self):
        settings = self.root / SETTINGS["claude"]
        settings.parent.mkdir()
        for bad in ["{broken", "[]", '{"hooks":[]}', '{"hooks":{},"hooks":{}}',
                    '{"hooks":{"PreToolUse":[{}]}}', '{"disableAllHooks":true}']:
            with self.subTest(bad=bad):
                settings.write_text(bad)
                self.install("claude", hooks=True, fail=True)
                self.assertEqual(settings.read_text(), bad)
                self.assertFalse((settings.parent / "skills").exists())
        outside = self.home / "outside.json"
        settings.rename(outside)
        settings.symlink_to(outside)
        self.install("claude", hooks=True, fail=True)
        self.assertTrue(settings.is_symlink())
        self.assertEqual(outside.read_text(), bad)

    def test_claude_hook_conflict_and_local_edits_stay_intact(self):
        dest = self.install("claude", hooks=True)
        settings = self.root / SETTINGS["claude"]
        data = json.loads(settings.read_text())
        data["hooks"]["PreToolUse"][0]["matcher"] = "^Other$"
        settings.write_text(json.dumps(data))
        self.install("claude", hooks=True, fail=True)
        self.assertEqual(json.loads(settings.read_text()), data)
        custom = dest / "scripts/bridge.py"
        custom.write_text("# local changes")
        self.install("claude", fail=True)
        self.assertEqual(custom.read_text(), "# local changes")

    def test_claude_stopped_guard_rechecks_source_before_allowing(self):
        dest = self.install("claude", hooks=True)
        signal = self.event("claude", "UserPromptSubmit", prompt="/eclipse-full Check")
        sid = self.session(signal["hookSpecificOutput"]["additionalContext"])
        source = self.root / "approval.json"
        source.write_text('{"allowed":true}')
        self.loop(dest, sid, "begin", "go")
        self.loop(dest, sid, "fact", "go", "pass", "approved", "--source", source.name,
                  "--pointer", "/allowed", "--expect-json", "true")
        self.loop(dest, sid, "guard", "go", COMMAND)
        self.loop(dest, sid, "close", "verified")
        self.assertEqual(self.event("claude", "Stop"), {})
        source.write_text('{"allowed":false}')
        for task in ("independent", "go"):
            self.loop(dest, sid, "begin", task)
            self.loop(dest, sid, "fact", task, "pass", "other.source")
            denied = self.event("claude", "PreToolUse", tool_name="Bash", tool_input={"command": COMMAND})
            self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
            self.loop(dest, sid, "close", "verified")
            self.assertEqual(self.event("claude", "Stop"), {})

    def test_session_guards_survive_finished_tasks(self):
        for host, prompt, stop, before, tool in (
            ("claude", "UserPromptSubmit", "Stop", "PreToolUse", "Bash"),
            ("gemini", "BeforeAgent", "AfterAgent", "BeforeTool", "run_shell_command"),
        ):
            dest = self.install(host, hooks=True)
            for outcome in ("needs_input", "retry_limit", "verified", "infeasible", "unverified"):
                with self.subTest(host=host, outcome=outcome):
                    def event(kind, **fields):
                        return self.event(host, kind, session_id=outcome, **fields)
                    def verdict(command=COMMAND):
                        result = event(before, tool_name=tool, tool_input={"command": command})
                        return result.get("decision") or result.get("hookSpecificOutput", {}).get("permissionDecision")

                    sid = self.session(event(prompt, prompt="/eclipse-full Check")
                                       ["hookSpecificOutput"]["additionalContext"])
                    def ctl(*args):
                        return self.loop(dest, sid, *args)

                    ctl("begin", "go")
                    source = self.root / (sid + ".json")
                    if outcome == "verified":
                        source.write_text('{"allowed":true}')
                        ctl("fact", "go", "pass", "approved", "--source", source.name,
                            "--pointer", "/allowed", "--expect-json", "true")
                    else:
                        ctl("fact", "go", "fail" if outcome == "infeasible" else "unknown", "pending")
                    ctl("guard", "go", COMMAND)
                    if outcome == "retry_limit":
                        self.assertIn(event(stop)["decision"], ("block", "deny"))
                        event(stop, stop_hook_active=True)
                    else:
                        ctl("close", outcome, *(["reason"] if outcome != "verified" else []))
                        self.assertEqual(event(stop), {})
                    self.assertEqual(event(prompt, prompt="continue"), {})
                    if outcome == "verified":
                        self.assertIsNone(verdict())
                        source.write_text('{"allowed":false}')
                    self.assertEqual(verdict(), "deny")
                    self.assertIsNone(verdict(COMMAND + "x"))
                    self.assertEqual(event(stop), {})

                    # A different task can reuse a fact name without inheriting its authority.
                    ctl("begin", "go")
                    ctl("fact", "go", "pass", "unrelated")
                    self.assertEqual(verdict(), "deny")
                    self.assertEqual(ctl("show")["goals"], {"go": "pass"})
                    ctl("close", "verified")
                    self.assertEqual(event(stop), {})
                    self.assertEqual(verdict(), "deny")
                    if outcome == "verified":
                        source.write_text('{"allowed":true}')
                    else:
                        ctl("--scope", "1", "fact", "go", "pass", "confirmed")
                    self.assertIsNone(verdict())
                    self.assertEqual(ctl("show")["status"], "verified")
