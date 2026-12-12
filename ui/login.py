"""Login page for SupportPilot."""

import streamlit as st

from agent.graph import new_thread_id
from db.users import authenticate

MAX_LOGIN_ATTEMPTS = 5

DEMO_ACCOUNTS = """
| Role | Email | Password |
|---|---|---|
| Customer | priya.sharma@gmail.com | capstonebatch2 |
| Customer | rahul.verma@gmail.com | capstonebatch2 |
| Customer | ananya.iyer@gmail.com | capstonebatch2 |
| Customer | arjun.mehta@gmail.com | capstonebatch2 |
| Admin | admin@supportpilot.com | capstoneadmin |
"""


def render_login() -> None:
    st.title("✈️ SupportPilot")
    st.caption("AI customer support and returns assistant")

    attempts = st.session_state.get("login_attempts", 0)
    if attempts >= MAX_LOGIN_ATTEMPTS:
        st.error("Too many failed attempts. Please refresh the page and try again.")
        return

    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", use_container_width=True)

    if submitted:
        user = authenticate(email, password)
        if user:
            st.session_state.user = user
            st.session_state.thread_id = new_thread_id()
            st.session_state.chat = []
            st.session_state.login_attempts = 0
            st.rerun()
        else:
            st.session_state.login_attempts = attempts + 1
            st.error("Invalid email or password.")

    with st.expander("🧪 Demo accounts for testing"):
        st.markdown(DEMO_ACCOUNTS)
