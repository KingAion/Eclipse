"""Run a local amendment through the unmodified controller in a disposable project."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

CONTROLLER = Path(__file__).resolve().parents[1] / "core/loop-transformer-v6/scripts/loop.py"


def main():
    with tempfile.TemporaryDirectory(prefix="delivery-") as workdir:
        source = Path(workdir) / "carrier.json"

        def run(*args):
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(CONTROLLER), "--session", "delivery", *args],
                cwd=workdir, check=True, text=True, stdout=subprocess.PIPE,
            )
            return json.loads(result.stdout)

        def show(label):
            report = run("show")
            print(f"{label:<24} {report['goals']['deliver']:<8} {report['issues']}")

        source.write_text('{"priority": true}\n', encoding="utf-8")
        run("begin", "deliver")
        run("fact", "priority", "pass", "carrier.priority", "--source", source.name,
            "--pointer", "/priority", "--expect-json", "true")
        run("fact", "backup", "unknown", "awaiting.reply")
        run("link", "deliver", "any", "priority", "backup")
        show("Priority available")
        source.write_text('{"priority": false}\n', encoding="utf-8")
        show("Priority withdrawn")
        run("fact", "backup", "pass", "backup.confirmation")
        show("Backup confirmed")
        run("close", "verified")


if __name__ == "__main__":
    main()
