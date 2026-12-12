"""Database queries and actions for the admin dashboard."""

import sqlite3

import pandas as pd

from db.database import get_connection

REVIEWABLE_STATUSES = ("Approved", "Rejected")


def get_summary() -> dict:
    """Numbers for the dashboard cards."""
    with get_connection() as conn:
        q = lambda sql: conn.execute(sql).fetchone()[0]
        return {
            "pending_returns": q(
                "SELECT COUNT(*) FROM returns WHERE status = 'Pending'"
            ),
            "total_returns": q("SELECT COUNT(*) FROM returns"),
            "total_orders": q("SELECT COUNT(*) FROM orders"),
            "tool_calls_today": q(
                "SELECT COUNT(*) FROM tool_logs WHERE date(created_at) = date('now')"
            ),
        }


def get_returns(status: str = "All") -> pd.DataFrame:
    """All returns with customer and product details, newest first."""
    sql = (
        "SELECT r.return_id, r.order_id, u.name AS customer, o.product_name AS product,"
        " r.reason, r.status, r.refund_amount, r.admin_note, r.created_at"
        " FROM returns r JOIN users u ON u.user_id = r.user_id"
        " JOIN orders o ON o.order_id = r.order_id"
    )
    params: tuple = ()
    if status != "All":
        sql += " WHERE r.status = ?"
        params = (status,)
    sql += " ORDER BY r.created_at DESC, r.return_id DESC"
    with get_connection() as conn:
        return pd.DataFrame([dict(r) for r in conn.execute(sql, params).fetchall()])


def review_return(return_id: str, decision: str, note: str, admin_id: int) -> dict:
    """Approve or reject a PENDING return. Only admins may do this."""
    if decision not in REVIEWABLE_STATUSES:
        return {"success": False, "error": "Decision must be Approved or Rejected."}
    note = (note or "").strip()
    if decision == "Rejected" and len(note) < 5:
        return {
            "success": False,
            "error": "Please give a reason (at least 5 characters) when rejecting.",
        }

    try:
        with get_connection() as conn:
            admin = conn.execute(
                "SELECT role FROM users WHERE user_id = ?", (admin_id,)
            ).fetchone()
            if not admin or admin["role"] != "admin":
                return {"success": False, "error": "Only admins can review returns."}

            row = conn.execute(
                "SELECT status FROM returns WHERE return_id = ?", (return_id,)
            ).fetchone()
            if row is None:
                return {"success": False, "error": f"Return {return_id} not found."}
            if row["status"] != "Pending":
                return {
                    "success": False,
                    "error": f"Return {return_id} is already {row['status']}.",
                }

            conn.execute(
                "UPDATE returns SET status = ?, admin_note = ?, reviewed_by = ?,"
                " updated_at = datetime('now') WHERE return_id = ?",
                (decision, note or None, admin_id, return_id),
            )
    except sqlite3.Error:
        return {
            "success": False,
            "error": "Could not update the return. Please try again.",
        }

    return {"success": True, "message": f"Return {return_id} marked as {decision}."}


def search_orders(text: str = "", limit: int = 100) -> pd.DataFrame:
    """Search orders by order ID, customer name/email or product."""
    sql = (
        "SELECT o.order_id, u.name AS customer, u.email, o.product_name AS product, o.category,"
        " o.price, o.status, o.order_date, o.delivery_date, o.courier, o.tracking_number"
        " FROM orders o JOIN users u ON u.user_id = o.user_id"
    )
    params: tuple = ()
    text = (text or "").strip()
    if text:
        like = f"%{text}%"
        sql += (
            " WHERE o.order_id LIKE ? OR u.name LIKE ? OR u.email LIKE ?"
            " OR o.product_name LIKE ?"
        )
        params = (like, like, like, like)
    sql += " ORDER BY o.order_date DESC LIMIT ?"
    with get_connection() as conn:
        return pd.DataFrame(
            [dict(r) for r in conn.execute(sql, (*params, limit)).fetchall()]
        )


def get_tool_logs(limit: int = 200) -> pd.DataFrame:
    """Most recent tool calls made by the agent."""
    sql = (
        "SELECT l.created_at, COALESCE(u.name, 'Unknown') AS user, l.tool_name,"
        " l.tool_input, CASE l.success WHEN 1 THEN 'Yes' ELSE 'No' END AS success"
        " FROM tool_logs l LEFT JOIN users u ON u.user_id = l.user_id"
        " ORDER BY l.log_id DESC LIMIT ?"
    )
    with get_connection() as conn:
        return pd.DataFrame([dict(r) for r in conn.execute(sql, (limit,)).fetchall()])
