"""Chat page: conversation with the SupportPilot agent + tool visibility."""

import json

import streamlit as st

from agent.graph import ask_agent

EXAMPLE_PROMPTS = [
    "Show my recent orders",
    "Where is my order ORD1003?",
    "What is your return policy?",
]

TOOL_LABELS = {
    "order_lookup": "Order lookup",
    "my_recent_orders": "Recent orders",
    "return_eligibility": "Return eligibility check",
    "create_return_request": "Create return",
    "return_status": "Return status",
    "policy_search": "Policy search",
}


def _render_tools(tools_used: list[dict]) -> None:
    """Show which tools the agent used and what they returned."""
    if not tools_used:
        return
    names = ", ".join(TOOL_LABELS.get(t["name"], t["name"]) for t in tools_used)
    with st.expander(f"🔧 Tools used: {names}"):
        for t in tools_used:
            st.markdown(
                f"**{TOOL_LABELS.get(t['name'], t['name'])}** — input: `{json.dumps(t['args'])}`"
            )
            try:
                st.json(json.loads(t["output"]), expanded=False)
            except (TypeError, ValueError):
                st.code(str(t["output"]))


def _render_message(msg: dict) -> None:
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "✈️"):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            _render_tools(msg.get("tools_used", []))


def render_chat() -> None:
    user = st.session_state.user
    chat = st.session_state.chat
    first_name = user["name"].split()[0]

    st.subheader(f"Hi {first_name} 👋 How can I help you today?")

    for msg in chat:
        _render_message(msg)

    # Quick-start buttons on an empty chat
    clicked = None
    if not chat:
        cols = st.columns(len(EXAMPLE_PROMPTS))
        for col, example in zip(cols, EXAMPLE_PROMPTS):
            if col.button(example, use_container_width=True):
                clicked = example

    prompt = st.chat_input("Ask about orders, returns or policies...") or clicked
    if not prompt:
        return

    user_msg = {"role": "user", "content": prompt}
    chat.append(user_msg)
    _render_message(user_msg)

    with st.spinner("SupportPilot is thinking..."):
        result = ask_agent(
            prompt,
            user["user_id"],
            user["role"],
            user["name"],
            st.session_state.thread_id,
        )

    reply = {
        "role": "assistant",
        "content": result["reply"],
        "tools_used": result["tools_used"],
    }
    chat.append(reply)
    _render_message(reply)
