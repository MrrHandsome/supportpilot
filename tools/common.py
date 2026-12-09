"""
Shared helpers for SupportPilot tools:
- reading the logged-in user from LangGraph config (never from the LLM)
- logging every tool call to the tool_logs table
"""

import json
import logging

from langchain_core.runnables import RunnableConfig

from db.database import get_connection

logger = logging.getLogger(__name__)


def get_current_user(config: RunnableConfig | None) -> tuple[int | None, str]:
    """Return (user_id, role) that our app passed in config['configurable']."""
    configurable = (config or {}).get("configurable", {})
    return configurable.get("user_id"), configurable.get("role", "customer")


def log_tool_call(
    user_id: int | None,
    tool_name: str,
    tool_input: dict,
    tool_output: dict,
    success: bool,
) -> None:
    """Save a tool call to the database. Never breaks the app if logging fails."""
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO tool_logs (user_id, tool_name, tool_input, tool_output, success)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    user_id,
                    tool_name,
                    json.dumps(tool_input, default=str),
                    json.dumps(tool_output, default=str),
                    int(success),
                ),
            )
    except Exception:
        logger.exception("Failed to log tool call for %s", tool_name)


def to_json(result: dict) -> str:
    """Convert a tool result to a JSON string for the LLM."""
    return json.dumps(result, default=str, ensure_ascii=False)
