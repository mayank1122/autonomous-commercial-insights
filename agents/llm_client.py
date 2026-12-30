import json
import os
import shutil
import subprocess
import tempfile
import time

from datetime import datetime, timezone
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent

CODEX_BIN = (
    os.environ.get("CODEX_BIN")
    or shutil.which("codex")
    or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
)


def call_llm(agent_name, prompt):

    start_time = time.monotonic()

    command = [
        CODEX_BIN,
        "exec",
        "--ephemeral",
        "--json",
        "--skip-git-repo-check",
        "--sandbox", "read-only",
        "--no-read-memories",
        "--no-subagents",
        "--web-search", "disabled",
        "--reasoning-summary", "none",
        "-"
    ]

    # Isolate each agent in a separate temporary directory.
    with tempfile.TemporaryDirectory() as temp_dir:

        result = subprocess.run(
            command,
            input=prompt,
            capture_output=True,
            text=True,
            cwd=temp_dir,
            timeout=300
        )

    messages = []
    usage = {}
    failed = False
    unexpected_tools = []

    prohibited_tools = {
        "command_execution",
        "file_change",
        "mcp_tool_call",
        "web_search",
        "collab_agent_tool_call",
        "tool_call"
    }

    for line in result.stdout.splitlines():

        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue

        event_type = event.get("type")

        if event_type == "item.completed":

            item = event.get("item", {})
            item_type = item.get("type")

            if item_type == "agent_message":
                messages.append(item.get("text", ""))

            if item_type in prohibited_tools:
                unexpected_tools.append(item_type)

        if event_type == "turn.completed":
            usage = event.get("usage", {})

        if event_type == "turn.failed":
            failed = True

    response = messages[-1] if messages else ""

    success = (
        result.returncode == 0
        and not failed
        and bool(response)
        and not unexpected_tools
    )

    execution_log = {
        "agent": agent_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "SUCCESS" if success else "FAILED",
        "duration_seconds": round(
            time.monotonic() - start_time, 2
        ),
        "token_usage": usage,
        "prompt": prompt,
        "response": response,
        "unexpected_tools": unexpected_tools
    }

    log_path = Path(os.environ.get(
        "LLM_LOG_PATH",
        str(PROJECT_DIR / "logs" / "llm_calls.jsonl")
    ))
    log_path.parent.mkdir(parents=True, exist_ok=True)

    with open(log_path, "a", encoding="utf-8") as file:
        file.write(json.dumps(execution_log) + "\n")

    if not success:
        raise RuntimeError(
            f"{agent_name}: Codex execution failed."
        )

    cleaned_response = response.strip()

    if cleaned_response.startswith("```"):
        lines = cleaned_response.splitlines()
        cleaned_response = "\n".join(lines[1:-1])

    return json.loads(cleaned_response), execution_log
