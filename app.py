"""
SupportPilot - AI customer support and returns agent.
Run: streamlit run app.py
"""

import logging
import os

import streamlit as st

from config.settings import LOG_DIR, OPENAI_API_KEY

st.set_page_config(page_title="SupportPilot", page_icon="✈️", layout="centered")


def setup_logging() -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(
                os.path.join(LOG_DIR, "supportpilot.log"), encoding="utf-8"
            )
        ],
    )


@st.cache_resource(show_spinner="Starting SupportPilot...")
def startup() -> bool:
    """Runs once per server: logging, sample data, policy index."""
    setup_logging()
    from db.seed_data import seed_database
    from rag.vector_store import get_vector_store

    seed_database()  # creates data only if the DB is empty
    get_vector_store()  # builds the policy index only if empty
    return True


def render_sidebar() -> None:
    from agent.graph import new_thread_id

    user = st.session_state.user
    with st.sidebar:
        st.markdown("### ✈️ SupportPilot")
        st.write(f"**{user['name']}**")
        st.caption(f"{user['email']} · {user['role'].title()}")

        if st.button("🗑️ Clear chat", use_container_width=True):
            st.session_state.chat = []
            st.session_state.thread_id = new_thread_id()  # new thread = fresh memory
            st.rerun()

        if st.button("🚪 Log out", use_container_width=True):
            for key in ("user", "chat", "thread_id"):
                st.session_state.pop(key, None)
            st.rerun()

        st.divider()
        with st.expander("🧪 Try these"):
            st.markdown(
                "- Show my recent orders\n"
                "- Where is ORD1003?\n"
                "- I want to return ORD1001\n"
                "- Can I return socks?\n"
                "- What is the status of RET-0002?"
            )


def main() -> None:
    if not OPENAI_API_KEY:
        st.error(
            "OpenAI API key not found. Add OPENAI_API_KEY to .env or Streamlit Secrets."
        )
        st.stop()

    try:
        startup()
    except Exception:
        logging.exception("Startup failed")
        st.error("SupportPilot could not start. Please check the logs and try again.")
        st.stop()

    from ui.chat import render_chat
    from ui.login import render_login

    if "user" not in st.session_state:
        render_login()
        return

    render_sidebar()

    if st.session_state.user["role"] == "admin":
        chat_tab, admin_tab = st.tabs(["💬 Chat", "🛡️ Admin dashboard"])
        with chat_tab:
            render_chat()
        with admin_tab:
            from ui.admin import render_admin

            render_admin()
    else:
        render_chat()


main()
