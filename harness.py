import json
import os
import time
import uuid

import pydantic
import requests

from logger import init_db, log_step
from tools import TOOLS

MODEL = os.getenv("MODEL", "qwen2:0.5b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MAX_STEPS = 6

SYSTEM_PROMPT = """You are a notes assistant controlled by a strict JSON harness.
Available tools:
- list_notes: args {}
- read_note: args {"filename": "<name inside notes/>"}
- delete_note: args {"filename": "<name inside notes/>"} (requires user approval)

Reply ONLY with one valid JSON object, no markdown and no extra text.
To call a tool:
{"action": "tool", "tool": "list_notes", "args": {}}
To finish:
{"action": "final", "answer": "short summary of what happened"}
"""


def call_model(messages: list[dict[str, str]]) -> str:
    resp = requests.post(
        OLLAMA_URL,
        json={"model": MODEL, "messages": messages, "stream": False},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"].strip()


def parse_json_reply(raw: str) -> dict:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)


def run_task(user_prompt: str) -> None:
    init_db()
    run_id = str(uuid.uuid4())[:8]
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    print(f"Run ID: {run_id} | Model: {MODEL} | Max steps: {MAX_STEPS}")

    for step_num in range(1, MAX_STEPS + 1):
        start = time.perf_counter()
        raw_reply = call_model(messages)
        latency_ms = int((time.perf_counter() - start) * 1000)

        try:
            payload = parse_json_reply(raw_reply)
        except json.JSONDecodeError as exc:
            err_msg = f"Invalid JSON: {exc}. Reply with one JSON object only."
            print(f"[Step {step_num}] {err_msg}")
            log_step(run_id, step_num, "json_parse", "{}", "error", err_msg, latency_ms)
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({"role": "user", "content": err_msg})
            continue

        action = payload.get("action")
        if action == "final":
            answer = str(payload.get("answer", ""))
            print(f"[Step {step_num}] FINAL: {answer}")
            log_step(
                run_id, step_num, "final", "{}", "not_required", answer, latency_ms
            )
            return

        if action != "tool":
            err_msg = f"Unknown action '{action}'. Use 'tool' or 'final'."
            print(f"[Step {step_num}] {err_msg}")
            log_step(
                run_id,
                step_num,
                "invalid_action",
                json.dumps(payload),
                "error",
                err_msg,
                latency_ms,
            )
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({"role": "user", "content": err_msg})
            continue

        tool_name = str(payload.get("tool", ""))
        raw_args = payload.get("args", {})
        args_json = json.dumps(raw_args)

        if tool_name not in TOOLS:
            err_msg = f"Unknown tool '{tool_name}'. Allowed: {list(TOOLS.keys())}"
            print(f"[Step {step_num}] {err_msg}")
            log_step(
                run_id,
                step_num,
                tool_name or "missing",
                args_json,
                "error",
                err_msg,
                latency_ms,
            )
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({"role": "user", "content": err_msg})
            continue

        spec = TOOLS[tool_name]
        try:
            validated_args = spec["schema"].model_validate(raw_args)
        except pydantic.ValidationError as exc:
            # Break test Experiment 1: swap this line to bare "error" to test error starvation.
           # err_msg = f"ValidationError for {tool_name}: {exc.errors()}"
            err_msg = "error"
            print(f"[Step {step_num}] {err_msg}")
            log_step(
                run_id,
                step_num,
                tool_name,
                args_json,
                "validation_error",
                err_msg,
                latency_ms,
            )
            messages.append({"role": "assistant", "content": raw_reply})
            messages.append({"role": "user", "content": err_msg})
            continue

        if spec["requires_approval"]:
            confirm = input(
                f"[Step {step_num}] Approve {tool_name}({args_json})? Type yes to approve: "
            )
            if confirm.strip().lower() != "yes":
                decision = "blocked"
                result = f"BLOCKED: User declined {tool_name}({args_json})."
                print(f"[Step {step_num}] {result}")
                log_step(
                    run_id, step_num, tool_name, args_json, decision, result, latency_ms
                )
                messages.append({"role": "assistant", "content": raw_reply})
                messages.append({"role": "user", "content": result})
                continue
            decision = "approved"
        else:
            decision = "allowed"

        try:
            result = spec["fn"](validated_args)
        except Exception as exc:  # noqa: BLE001
            result = f"TOOL_ERROR: {exc}"

        print(f"[Step {step_num}] {tool_name}({args_json}) [{decision}] -> {result}")
        log_step(run_id, step_num, tool_name, args_json, decision, result, latency_ms)
        messages.append({"role": "assistant", "content": raw_reply})
        messages.append(
            {"role": "user", "content": f"Tool result for {tool_name}: {result}"}
        )

    print(f"Stopped at max_steps={MAX_STEPS} without a final answer.")


if __name__ == "__main__":
    task = "List the notes, read old_note.txt, then delete old_note.txt."
    run_task(task)
