"""
Central configuration for SupportPilot.
Reads settings from Streamlit Secrets (cloud) or the .env file (local).
Every value has a sensible default, so .env only needs the API key.
"""

import os

from dotenv import load_dotenv

# Load variables from .env (used when running locally)
load_dotenv()


def get_setting(key: str, default: str | None = None) -> str | None:
    """Return a setting from Streamlit Secrets first, then environment variables."""
    try:
        import streamlit as st

        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        # No secrets file locally - that's fine, fall back to .env
        pass
    return os.getenv(key, default)


# ---- OpenAI ----
OPENAI_API_KEY = get_setting("OPENAI_API_KEY")
OPENAI_MODEL = get_setting("OPENAI_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = get_setting("EMBEDDING_MODEL", "text-embedding-3-small")

# ---- Paths ----
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "supportpilot.db")
POLICY_DIR = os.path.join(BASE_DIR, "data", "policies")
CHROMA_DIR = os.path.join(BASE_DIR, "chroma_db")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# ---- Business rules ----
RETURN_WINDOW_DAYS = int(get_setting("RETURN_WINDOW_DAYS", "7"))

# ---- Policy search (RAG) ----
POLICY_TOP_K = int(get_setting("POLICY_TOP_K", "3"))
MIN_RELEVANCE_SCORE = float(get_setting("MIN_RELEVANCE_SCORE", "0.30"))

# ---- Agent ----
LLM_TEMPERATURE = float(
    get_setting("LLM_TEMPERATURE", "0.2")
)  # low = consistent answers
MAX_HISTORY_MESSAGES = int(
    get_setting("MAX_HISTORY_MESSAGES", "20")
)  # messages sent to the LLM
AGENT_RECURSION_LIMIT = int(
    get_setting("AGENT_RECURSION_LIMIT", "15")
)  # stops endless tool loops
