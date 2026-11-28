"""
SQLite storage layer — free, zero-config, file-based.
Used by: Governance Agent (audit log), Cost Optimization Agent (cost log),
Outcome Integrity Agent (past outcome history).
"""
import sqlite3
import json
import time
from contextlib import contextmanager
from config import settings


def _init_db():
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL,
                agent TEXT,
                decision TEXT,
                reason TEXT,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS cost_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL,
                step TEXT,
                model_used TEXT,
                latency_ms REAL,
                tokens_estimate INTEGER,
                llm_invoked INTEGER
            );

            CREATE TABLE IF NOT EXISTS outcome_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL,
                incident_type TEXT,
                action_taken TEXT,
                success INTEGER,
                notes TEXT
            );
            """
        )


@contextmanager
def get_conn():
    conn = sqlite3.connect(settings.SQLITE_DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def log_audit(agent: str, decision: str, reason: str, metadata: dict = None):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO audit_log (ts, agent, decision, reason, metadata) VALUES (?, ?, ?, ?, ?)",
            (time.time(), agent, decision, reason, json.dumps(metadata or {})),
        )


def log_cost(step: str, model_used: str, latency_ms: float, tokens_estimate: int, llm_invoked: bool):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO cost_log (ts, step, model_used, latency_ms, tokens_estimate, llm_invoked)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (time.time(), step, model_used, latency_ms, tokens_estimate, int(llm_invoked)),
        )


def log_outcome(incident_type: str, action_taken: str, success: bool, notes: str = ""):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO outcome_history (ts, incident_type, action_taken, success, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (time.time(), incident_type, action_taken, int(success), notes),
        )


def get_success_rate(incident_type: str, action_taken: str) -> float:
    """Used by Outcome Integrity Agent to gauge confidence from history."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT success FROM outcome_history WHERE incident_type = ? AND action_taken = ?",
            (incident_type, action_taken),
        ).fetchall()
    if not rows:
        return 0.5  # neutral prior — no history yet
    return sum(r[0] for r in rows) / len(rows)


def fetch_cost_summary():
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM cost_log").fetchone()[0]
        llm_calls = conn.execute("SELECT COUNT(*) FROM cost_log WHERE llm_invoked = 1").fetchone()[0]
    skipped_pct = 0 if total == 0 else round(100 * (1 - llm_calls / total), 1)
    return {"total_steps": total, "llm_calls": llm_calls, "llm_skipped_pct": skipped_pct}


def fetch_audit_log(limit: int = 50):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT ts, agent, decision, reason, metadata FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return rows


_init_db()
