"""Opt-in Hermes plugin. Each process must explicitly select its local project."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BRIDGE = Path(__file__).resolve().parents[2] / "skills/eclipse-v6/scripts/bridge.py"


def call(kind, session_id, **fields):
    root = os.getenv("ECLIPSE_ROOT")
    if not session_id or not root or not Path(root).is_absolute() or not Path(root).is_dir():
        return {}
    explicit = kind == "UserPromptSubmit" and re.match(
        r"^\s*(?:[$/@]eclipse-|loop\s+|eclipse-v6\s+)", fields.get("prompt", ""), re.I
    )
    if not explicit and not (Path(root) / ".loop-v6").is_dir():
        return {}
    event = dict(hook_event_name=kind, session_id=session_id, **fields)
    try:
        process = subprocess.run(
            [sys.executable, "-I", "-B", str(BRIDGE), "hermes", root],
            input=json.dumps(event), text=True, capture_output=True, timeout=3, check=True,
        )
        return json.loads(process.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"systemMessage": "Eclipse verification unavailable."}


def before_turn(session_id=None, user_message=None, **kwargs):
    result = call("UserPromptSubmit", session_id, prompt=user_message or "")
    message = result.get("context") or result.get("systemMessage")
    if message:
        return {"context": message}


def shell(kind, tool_name, args, session_id, result=None):
    if tool_name != "terminal" or not isinstance(args, dict):
        return {}
    # Some clients provide a task ID only. A task ID is not a session identifier.
    code = None
    if isinstance(result, str):
        try:
            result = json.loads(result)
        except ValueError:
            result = None
    if isinstance(result, dict):
        code = result.get("exit_code")
    return call(kind, session_id, tool_name=tool_name,
                tool_input={"command": args.get("command")}, tool_response={"exit_code": code})


def before_tool(tool_name=None, args=None, session_id=None, **kwargs):
    response = shell("PreToolUse", tool_name, args, session_id)
    if response.get("deny"):
        return {"action": "block", "message": response["deny"]}


def after_tool(tool_name=None, args=None, result=None, session_id=None, **kwargs):
    shell("PostToolUse", tool_name, args, session_id, result)


def register(ctx):
    ctx.register_hook("pre_llm_call", before_turn)
    ctx.register_hook("pre_tool_call", before_tool)
    ctx.register_hook("post_tool_call", after_tool)
