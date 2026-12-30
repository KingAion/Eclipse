"""Translate native events to the Eclipse controller. Run locally with python3 -I -B."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

spec = importlib.util.spec_from_file_location("eclipse_controller", Path(__file__).with_name("loop.py"))
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)

# Only the declared events and shell tools have an equivalent in the controller.
COMMON = ("UserPromptSubmit", "PreToolUse", "PostToolUse")
EVENTS = {
    "claude": {**{k: k for k in (*COMMON, "Stop", "PreCompact", "PostCompact", "SessionEnd")},
               "PostToolUseFailure": "PostToolUse"},
    "gemini": {"BeforeAgent": "UserPromptSubmit", "AfterAgent": "Stop",
               "BeforeTool": "PreToolUse", "AfterTool": "PostToolUse",
               "PreCompress": "PreCompact", "SessionEnd": "SessionEnd"},
    "opencode": {k: k for k in (*COMMON, "PreCompact")},
    "hermes": {k: k for k in COMMON},
}
SHELLS = {"claude": {"Bash"}, "gemini": {"run_shell_command"},
          "opencode": {"bash", "shell"}, "hermes": {"terminal"}}
FULL = re.compile(r"^\s*(?:[$/@]?eclipse-v6\s+)?loop full\b", re.I)


def convert(host, root, event):
    native = event["hook_event_name"]
    kind = EVENTS[host].get(native)
    session = event.get("session_id")
    if not kind or not isinstance(session, str) or not session:
        return {}
    # Do not reflect an arbitrary client identifier into shell instructions.
    key = host + "-" + hashlib.sha256(session.encode()).hexdigest()[:24]
    data = {"hook_event_name": kind, "session_id": key}
    prompt = event.get("prompt") or ""
    explicit = kind == "UserPromptSubmit" and FULL.match(prompt)
    if kind == "UserPromptSubmit":
        data["prompt"] = FULL.sub("Loop Full", prompt, count=1)
    if kind in COMMON[1:]:
        if event.get("tool_name") not in SHELLS[host]:
            return {}
        args = event.get("tool_input") or {}
        cmd = args.get("command", args.get("cmd"))
        if not isinstance(cmd, str):
            return {}
        data.update(tool_name="Bash", tool_input={"command": cmd})
        response = event.get("tool_response")
        code = response.get("exit_code", response.get("exitCode")) if isinstance(response, dict) else None
        data["tool_response"] = {"exit_code": 1 if native == "PostToolUseFailure" else code}
    if kind == "Stop":
        data["stop_hook_active"] = bool(event.get("stop_hook_active"))
    result = controller.hook(root, data) or {}
    fields = result.get("hookSpecificOutput", {})
    reason = fields.get("permissionDecisionReason") if fields.get("permissionDecision") == "deny" else None
    note = fields.get("additionalContext", "")
    if explicit or (kind == "UserPromptSubmit" and note):
        note = (note + " | " if note else "") + "Eclipse: use --session " + key + " for this project."
    if host == "gemini":
        if reason or result.get("decision") == "block":
            return {"decision": "deny", "reason": reason or result["reason"]}
        if note and native in ("BeforeAgent", "AfterTool"):
            return controller.context(native, note)
        return {"systemMessage": result["systemMessage"]} if result.get("systemMessage") else {}
    if host == "claude":
        return controller.context(native, note) if note else result
    if reason:
        return {"deny": reason}
    return {"context": note} if note else {}


if __name__ == "__main__":
    try:
        host, path = sys.argv[1:]
        root = Path(path).resolve(strict=True)
        if not root.is_dir():
            raise ValueError("project directory required")
        output = convert(host, root, json.load(sys.stdin))
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        # Opt-in assistance only. Never grant a tool permission on invalid input.
        output = {"systemMessage": "Eclipse v6 | Cannot verify this event."}
    print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))
