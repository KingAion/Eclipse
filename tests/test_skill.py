"""Black-box checks for the shipped skill, installer and optional hook protocol."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path("skills/eclipse-v6")
CONTROLLER = ROOT / SKILL / "scripts/loop.py"


class SkillTest(unittest.TestCase):
    def setUp(self):
        workdir = TemporaryDirectory()
        self.addCleanup(workdir.cleanup)
        self.project = Path(workdir.name)

    def invoke(self, *args, data=None, success=True):
        result = subprocess.run(
            [sys.executable, "-I", "-B", *map(str, args)], cwd=self.project,
            text=True, input=data, capture_output=True,
            env={**os.environ, "CODEX_HOME": str(self.project / "home")},
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout.strip()

    def loop(self, *args, data=None, success=True):
        out = self.invoke(CONTROLLER, "--session", "demo", *args, data=data, success=success)
        return json.loads(out) if out and success else {}

    def test_delivery_demo(self):
        out = self.invoke(ROOT / "examples/delivery.py")
        self.assertEqual([line.split()[2] for line in out.splitlines()], ["pass", "unknown", "pass"])

    def test_eclipse_full_from_installed_hook(self):
        self.invoke(ROOT / "scripts/install.py", "--project", ".", "--hooks")
        installed = self.project / ".agents/skills/eclipse-v6"
        manifest = (installed / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: eclipse-v6", manifest.split("---")[1].splitlines())
        hooks = json.loads((self.project / ".codex/hooks.json").read_text())["hooks"]
        command = hooks["UserPromptSubmit"][0]["hooks"][0]["command"]
        self.assertIn("eclipse-v6/scripts/loop.py", command)
        controller = installed / "scripts/loop.py"
        for prompt, full in [("$eclipse-v6 Loop Full\nПоправка", True),
                             ("$eclipse-v6 Проверь срок", False),
                             ("$eclipse-v60 Loop Full", False)]:
            with self.subTest(prompt=prompt):
                event = dict(hook_event_name="UserPromptSubmit", session_id="demo", prompt=prompt)
                out = self.invoke(controller, "hook", data=json.dumps(event))
                if full:
                    self.assertIn("recheck affected links", json.loads(out)["hookSpecificOutput"]["additionalContext"])
                else:
                    self.assertEqual(out, "")

    def test_mode_prefixes_are_explicit_and_do_not_create_journals(self):
        def ask(prompt):
            event = dict(hook_event_name="UserPromptSubmit", session_id="demo", prompt=prompt)
            return self.loop("hook", data=json.dumps(event)).get("hookSpecificOutput", {}).get("additionalContext", "")
        for start in ("$", "/", "/prompts:"):
            self.assertIn("Light", ask(start + "eclipse-light Check now"))
            self.assertIn("Full", ask(start + "eclipse-full Check now"))
        for prompt in ("$eclipse-full-name", "Describe /eclipse-light", "Loop Fully", "Do it", None):
            self.assertEqual(ask(prompt), "")
        self.assertFalse((self.project / ".loop-v6").exists())

    def test_user_install_uses_eclipse_id(self):
        self.invoke(ROOT / "scripts/install.py", "--user")
        installed = self.project / "home/skills/eclipse-v6"
        self.assertEqual((installed / "SKILL.md").read_bytes(), (ROOT / SKILL / "SKILL.md").read_bytes())

    def test_coverage_and_partial_evidence(self):
        self.loop("begin", "ready")
        self.loop("fact", "signed", "pass", "check.signature")
        self.loop("link", "ready", "all", "signed", "receipt")
        self.assertEqual(self.loop("show")["goals"]["ready"], "unknown")
        self.assertIn(["receipt", "unknown", "missing"], self.loop("coverage")["ready"]["evidence"])
        self.loop("close", "verified", success=False)
        self.loop("fact", "receipt", "pass", "check.receipt")
        self.assertEqual(self.loop("close", "verified")["status"], "verified")

    def test_json_updates_and_unknown(self):
        file = self.project / "data.json"
        file.write_text('{"count": 7, "note": "old"}')
        self.loop("begin", "count")
        self.loop("fact", "count", "pass", "observed", "--source", file.name,
                  "--pointer", "/count", "--expect-json", "7")
        for updated, expected in [('{"note":"old","count":7}', "pass"),
                                  ('{"count":7,"note":"new"}', "pass"),
                                  ('{"count":8}', "fail"), ('{}', "unknown")]:
            file.write_text(updated)
            self.assertEqual(self.loop("show")["goals"]["count"], expected)

    def test_amendment_invalidates_only_dependent_receipt(self):
        self.loop("begin", "receipt", "audit")
        self.loop("fact", "route", "pass", "route.first")
        self.loop("fact", "receipt", "pass", "signed", "--after", "route")
        self.loop("fact", "audit", "pass", "other.source")
        self.loop("fact", "route", "fail", "route.cancelled")
        self.assertEqual(self.loop("show")["goals"], {"receipt": "unknown", "audit": "pass"})

    def test_cycle_rejected_and_previous_state_preserved(self):
        self.loop("begin", "a")
        self.loop("link", "a", "any", "b", "c")
        self.loop("link", "b", "all", "a", "c", success=False)
        self.loop("fact", "c", "pass", "proof")
        self.assertEqual(self.loop("show")["goals"]["a"], "pass")

    def test_one_attempt_guard(self):
        command = "echo demo"
        event = json.dumps(dict(hook_event_name="PreToolUse", session_id="demo",
                                tool_name="Bash", tool_input={"command": command}))

        def denied():
            result = self.loop("hook", data=event)
            return result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"

        self.loop("begin", "ready")
        self.loop("fact", "ready", "unknown", "pending")
        self.loop("guard", "ready", command, "--once")
        self.assertTrue(denied())
        self.loop("fact", "ready", "pass", "evidence")
        self.assertFalse(denied())
        self.assertTrue(denied())

    def test_install_preserves_existing_files(self):
        installer = ROOT / "scripts/install.py"
        conf_dir = self.project / ".codex"
        conf_dir.mkdir()
        conf = conf_dir / "hooks.json"
        conf.write_text('{"hooks":{}}')
        self.invoke(installer, "--project", ".", "--hooks")
        self.assertEqual(conf.read_text(), '{"hooks":{}}')
        self.assertIn("PreToolUse", json.loads((conf_dir / "hooks.loop-v6.candidate.json").read_text())["hooks"])
        dest = self.project / ".agents/skills" / SKILL.name / "SKILL.md"
        self.assertEqual(dest.read_bytes(), (ROOT / SKILL / "SKILL.md").read_bytes())
        ui = (dest.parent / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn('display_name: "Eclipse"', ui)
        self.assertIn(f"${SKILL.name}", ui)
        self.invoke(installer, "--project", ".")
        dest.write_text("custom")
        self.invoke(installer, "--project", ".", success=False)
        self.assertEqual(dest.read_text(), "custom")


if __name__ == "__main__":
    unittest.main()
