"""Admin dashboard: review returns, search orders, see tool logs."""

import streamlit as st
import glob
import os

from config.settings import POLICY_DIR

from db.admin_queries import (
    get_returns,
    get_summary,
    get_tool_logs,
    review_return,
    search_orders,
)


def _render_summary() -> None:
    s = get_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pending returns", s["pending_returns"])
    c2.metric("Total returns", s["total_returns"])
    c3.metric("Total orders", s["total_orders"])
    c4.metric("Tool calls today", s["tool_calls_today"])


def _render_returns(admin_id: int) -> None:
    status = st.selectbox(
        "Filter by status", ["All", "Pending", "Approved", "Rejected"]
    )
    df = get_returns(status)
    if df.empty:
        st.info("No returns found.")
    else:
        st.dataframe(df, hide_index=True, width="stretch")

    st.markdown("#### Review a pending return")
    pending = get_returns("Pending")
    if pending.empty:
        st.success("No pending returns. All caught up! 🎉")
        return

    labels = {
        f"{r.return_id} · {r.customer} · {r.product} · Rs. {r.refund_amount:,.0f}": r.return_id
        for r in pending.itertuples()
    }
    choice = st.selectbox("Pending return", list(labels))
    selected = pending[pending["return_id"] == labels[choice]].iloc[0]
    st.write(f"**Reason given by customer:** {selected['reason']}")

    note = st.text_area(
        "Note for the customer (required when rejecting)", key="review_note"
    )
    col_a, col_r = st.columns(2)
    decision = None
    if col_a.button("✅ Approve", width="stretch"):
        decision = "Approved"
    if col_r.button("❌ Reject", width="stretch"):
        decision = "Rejected"

    if decision:
        result = review_return(labels[choice], decision, note, admin_id)
        if result["success"]:
            st.session_state.admin_flash = result["message"]
            st.rerun()
        else:
            st.error(result["error"])


def _render_orders() -> None:
    text = st.text_input("Search by order ID, customer name, email or product")
    df = search_orders(text)
    st.caption(f"{len(df)} order(s) shown")
    st.dataframe(df, hide_index=True, width="stretch")


def _render_logs() -> None:
    df = get_tool_logs()
    if df.empty:
        st.info("No tool calls yet. Chat with the agent to see them here.")
    else:
        st.dataframe(df, hide_index=True, width="stretch")


def render_admin() -> None:
    user = st.session_state.user
    if user["role"] != "admin":  # defence in depth: never trust the UI alone
        st.error("You do not have access to this page.")
        return

    if msg := st.session_state.pop("admin_flash", None):
        st.success(msg)

    _render_summary()
    returns_tab, orders_tab, logs_tab, policies_tab = st.tabs(
        ["📦 Returns", "🧾 Orders", "🔧 Tool logs", "📚 Policies"]
    )
    with returns_tab:
        _render_returns(user["user_id"])
    with orders_tab:
        _render_orders()
    with logs_tab:
        _render_logs()
    with policies_tab:
        _render_policies()


def _render_policies() -> None:
    files = sorted(glob.glob(os.path.join(POLICY_DIR, "*.md")))
    if not files:
        st.warning("No policy documents found.")
        return

    names = [os.path.basename(f) for f in files]
    choice = st.selectbox("Policy document", names)
    path = os.path.join(POLICY_DIR, choice)
    with open(path, encoding="utf-8") as f:
        current = f.read()

    view_tab, edit_tab = st.tabs(["👁️ View", "✏️ Edit"])
    with view_tab:
        st.markdown(current)

    with edit_tab:
        st.caption(
            "Changes on the live app are temporary and reset when the app restarts. "
            "For permanent changes, edit the file in the GitHub repo."
        )
        new_text = st.text_area(
            "Policy text (Markdown)", value=current, height=400, key=f"edit_{choice}"
        )
        if st.button("💾 Save and rebuild index", width="stretch"):
            if len(new_text.strip()) < 20:
                st.error("Policy text is too short.")
            elif new_text == current:
                st.info("No changes to save.")
            else:
                from rag.vector_store import get_vector_store

                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_text)
                with st.spinner("Saving and rebuilding index..."):
                    try:
                        get_vector_store(reset=True)
                        st.session_state.admin_flash = (
                            f"{choice} saved and index rebuilt."
                        )
                        st.rerun()
                    except Exception:
                        st.error(
                            "Saved, but the index could not be rebuilt. Please check the logs."
                        )

    st.divider()
    if st.button("🔄 Rebuild policy index", width="stretch"):
        from rag.vector_store import get_vector_store

        with st.spinner("Rebuilding index..."):
            try:
                store = get_vector_store(reset=True)
                st.success(
                    f"Index rebuilt: {store._collection.count()} chunks from {len(files)} documents."
                )
            except Exception:
                st.error("Could not rebuild the index. Please check the logs.")
