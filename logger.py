import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

DB_PATH = "traces.db"
CT = ZoneInfo("America/Chicago")


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                step_num INTEGER NOT NULL,
                tool_name TEXT NOT NULL,
                args_json TEXT NOT NULL,
                permission_decision TEXT NOT NULL,
                result_or_error TEXT NOT NULL,
                latency_ms INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def log_step(
    run_id: str,
    step_num: int,
    tool_name: str,
    args_json: str,
    permission_decision: str,
    result_or_error: str,
    latency_ms: int,
) -> None:
    created_at = datetime.now(CT).isoformat()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO steps (run_id, step_num, tool_name, args_json, permission_decision, result_or_error, latency_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                step_num,
                tool_name,
                args_json,
                permission_decision,
                result_or_error,
                latency_ms,
                created_at,
            ),
        )
        conn.commit()
    finally:
        conn.close()
