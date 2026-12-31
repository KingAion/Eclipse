"""Translate native events to the Eclipse controller. Run locally with python3 -I -B."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

spec = importlib.util.spec_from_file_location("eclipse_controller", Path(__file__).with_name("loop.py"))
controller = importlib.util.module_from_spec(spec)
spec.loader.exec_module(controller)

# Only the declared events and shell tools have an equivalent in the controller.
COMMON = ("UserPromptSubmit", "PreToolUse", "PostToolUse")
EVENTS = {
    "claude": {**{k: k for k in (*COMMON, "Stop", "PreCompact", "PostCompact", "SessionEnd")},
               "PostToolUseFailure": "PostToolUse", "UserPromptExpansion": "UserPromptSubmit"},
    "gemini": {"BeforeAgent": "UserPromptSubmit", "AfterAgent": "Stop",
               "BeforeTool": "PreToolUse", "AfterTool": "PostToolUse",
               "PreCompress": "PreCompact", "SessionEnd": "SessionEnd"},
    "opencode": {k: k for k in (*COMMON, "PreCompact")},
    "hermes": {k: k for k in COMMON},
}
SHELLS = {"claude": {"Bash"}, "gemini": {"run_shell_command"},
          "opencode": {"bash", "shell"}, "hermes": {"terminal"}}


IDE_BLOCK = re.compile(r"<(ide_opened_file|ide_selection)\b[^>]*>.*?</\1>", re.S)
IDE_PATH = re.compile(r"(?:@|file://|/|\./|~/|[a-zA-Z]:[\\/])[^\r\n<>]+\.[\w-]+(?::\d+(?::\d+)?)?")


def claude_prompt(event):
    """Prefer Claude's parsed slash command. Never search arbitrary selected text."""
    if event["hook_event_name"] == "UserPromptExpansion":
        name = event.get("command_name")
        if event.get("expansion_type") != "slash_command" or name not in (
                "eclipse-light", "eclipse-full", "eclipse-v6"):
            return None
        args = event.get("command_args") or ""
        return "/" + name + " " + args if isinstance(args, str) else None
    # Older clients may only send UserPromptSubmit with leading VS Code context.
    prompt = event.get("prompt")
    if not isinstance(prompt, str):
        return None
    prompt = prompt.lstrip()
    while True:
        block = IDE_BLOCK.match(prompt)
        if block:
            prompt = prompt[block.end():].lstrip()
            continue
        first, newline, rest = prompt.partition("\n")
        if newline and IDE_PATH.fullmatch(first.rstrip()) and not controller.requested_mode(first):
            prompt = rest.lstrip()
            continue
        return prompt


def prompt_marker(event, session, mode):
    """Correlate Claude's submit and expansion without storing any prompt text."""
    token = event.get("prompt_id")
    if not isinstance(token, str) or not token:
        return None
    tag = hashlib.sha256(f"{session}:{token}:{mode}".encode()).hexdigest()
    try:
        return Path(tempfile.gettempdir()) / (".eclipse-" + tag)
    except OSError:
        return None


def consume_marker(path):
    try:
        info = path.lstat()
        if stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_size == 0:
            path.unlink()
            return True
    except OSError:
        pass
    return False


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
    if host == "claude" and kind == "UserPromptSubmit":
        prompt = claude_prompt(event)
        if prompt is None:
            return {}
    mode = controller.requested_mode(prompt) if kind == "UserPromptSubmit" else None
    marker = None
    if host == "claude" and mode and prompt.lstrip().startswith("/eclipse-"):
        marker = prompt_marker(event, key, mode)
        if marker and native == "UserPromptExpansion" and consume_marker(marker):
            return {}
    if kind == "UserPromptSubmit":
        data["prompt"] = prompt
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
    if mode == "full" or (kind == "UserPromptSubmit" and mode != "light" and note):
        note = (note + " | " if note else "") + "Eclipse: use --session " + key + " for this project."
    if host == "gemini":
        if reason or result.get("decision") == "block":
            return {"decision": "deny", "reason": reason or result["reason"]}
        if note and native in ("BeforeAgent", "AfterTool"):
            return controller.context(native, note)
        return {"systemMessage": result["systemMessage"]} if result.get("systemMessage") else {}
    if host == "claude":
        if marker and note and native == "UserPromptSubmit":
            # Missing temporary storage may duplicate a hint, never suppress it.
            try:
                marker.touch(mode=0o600, exist_ok=False)
            except OSError:
                pass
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
