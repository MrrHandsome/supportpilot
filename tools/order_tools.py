"""
Order tools for SupportPilot.
- lookup_order / list_orders: plain business logic (easy to test)
- order_lookup / my_recent_orders: @tool wrappers used by the agent
"""

import re
import sqlite3
from datetime import date

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from db.database import get_connection
from tools.common import get_current_user, log_tool_call, to_json

ORDER_ID_PATTERN = re.compile(r"^ORD\d{4}$")


def normalize_order_id(order_id: str) -> str:
    """' ord1001 ' -> 'ORD1001'"""
    return (order_id or "").strip().upper()


def _days_since(date_text: str | None) -> int | None:
    if not date_text:
        return None
    return (date.today() - date.fromisoformat(date_text)).days


# ---------------- Business logic ----------------
def lookup_order(order_id: str, user_id: int | None, role: str) -> dict:
    """Find one order. Customers can only see their own orders; admins see all."""
    order_id = normalize_order_id(order_id)

    if not ORDER_ID_PATTERN.match(order_id):
        return {
            "found": False,
            "error": f"'{order_id}' is not a valid order ID. Order IDs look like ORD1001.",
        }

    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT o.*, u.name AS customer_name FROM orders o"
                " JOIN users u ON u.user_id = o.user_id WHERE o.order_id = ?",
                (order_id,),
            ).fetchone()
            existing_return = conn.execute(
                "SELECT return_id, status FROM returns WHERE order_id = ?"
                " ORDER BY created_at DESC LIMIT 1",
                (order_id,),
            ).fetchone()
    except sqlite3.Error:
        return {
            "found": False,
            "error": "The order system is temporarily unavailable. Please try again.",
        }

    # Same message whether the order doesn't exist or belongs to someone else,
    # so customers can't discover other people's order IDs.
    if row is None or (role != "admin" and row["user_id"] != user_id):
        return {
            "found": False,
            "error": f"No order with ID {order_id} was found on your account.",
        }

    order = dict(row)
    order["is_returnable"] = bool(order["is_returnable"])
    order["days_since_delivery"] = _days_since(order["delivery_date"])
    order["existing_return"] = dict(existing_return) if existing_return else None

    if role != "admin":
        order.pop("user_id", None)
    return {"found": True, "order": order}


def list_order(user_id: int | None, role: str, limit: int = 10) -> dict:
    """List recent orders: the customer's own, or all orders for admins."""
    try:
        with get_connection() as conn:
            if role == "admin":
                rows = conn.execute(
                    "SELECT order_id, product_name, status, order_date FROM orders"
                    " ORDER BY order_date DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT order_id, product_name, status, order_date FROM orders"
                    " WHERE user_id = ? ORDER BY order_date DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
    except sqlite3.Error:
        return {
            "found": False,
            "error": "The order system is temporarily unavailable. Please try again.",
        }

    if not rows:
        return {"found": False, "error": "No orders were found on your account."}
    return {"found": True, "orders": [dict(r) for r in rows]}


# ---------------- Agent tools ----------------
@tool
def order_lookup(order_id: str, config: RunnableConfig) -> str:
    """Get the status, delivery date, courier, tracking number and return details of ONE order.
    Use this when the user gives an order ID (format ORD1001) or asks about a specific order.
    """
    user_id, role = get_current_user(config)
    result = lookup_order(order_id, user_id, role)
    log_tool_call(
        user_id, "order_lookup", {"order_id": order_id}, result, result["found"]
    )
    return to_json(result)


@tool
def my_recent_orders(config: RunnableConfig) -> str:
    """List the user's recent orders with their order IDs and status.
    Use this when the user does not remember the order ID or asks to see their orders.
    """
    user_id, role = get_current_user(config)
    result = list_order(user_id, role)
    log_tool_call(user_id, "my_recent_orders", {}, result, result["found"])
    return to_json(result)
