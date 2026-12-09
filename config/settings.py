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
        # No secrets file locally - that is fine, fall back to .env
        pass
    return os.getenv(key, default)

# ---- OpenAI ----
OPENAI_API_KEY = get_setting("OPENAI_API_KEY")
OPENAI_MODEL = get_setting("OPENAI_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = get_setting("EMBEDDING_MODEL", "text-embedding-3-small")

# ---- Paths ----
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "supportpilot.db")
CHROMA_DIR = os.path.join(BASE_DIR, "chroma_db")
POLICY_DIR = os.path.join(BASE_DIR, "data", "policies")

# ---- Business rules ----
RETURN_WINDOW_DAYS = 7