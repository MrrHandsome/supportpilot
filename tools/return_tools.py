"""
Return tools for SupportPilot.
All validation rules live here in code, so the LLM cannot skip them.

Business logic: check_eligibility, create_return, get_return_status
Agent tools:    return_eligibility, create_return_request, return_status
"""

import re
import sqlite3

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from pydantic import BaseModel, Field, ValidationError

from config.settings import RETURN_WINDOW_DAYS
from db.database import get_connection
from tools.common import get_current_user, log_tool_call, to_json
from tools.order_tools import lookup_order, normalize_order_id

RETURN_ID_PATTERN = re.compile(r"^RET-?(\d{4})$")
BLOCKING_RETURN_STATUSES = ("Pending", "Approved")


class ReturnRequest(BaseModel):
    """Validated input for creating a return."""

    order_id: str = Field(pattern=r"^ORD\d{4}$")
    reason: str = Field(min_length=3, max_length=300)


def normalize_return_id(return_id: str) -> str:
    """' ret0001 ' -> 'RET-0001'"""
    match = RETURN_ID_PATTERN.match((return_id or "").strip().upper())
    return f"RET-{match.group(1)}" if match else (return_id or "").strip().upper()


# ---------------- Business logic ----------------
def check_eligibility(order_id: str, user_id: int | None, role: str) -> dict:
    """Check every return rule. Returns {'eligible': bool, 'reason': str, ...}."""
    lookup = lookup_order(order_id, user_id, role)
    if not lookup["found"]:
        return {"eligible": False, "reason": lookup["error"]}

    order = lookup["order"]
    oid = order["order_id"]

    if order["status"] != "Delivered":
        return {
            "eligible": False,
            "order_id": oid,
            "reason": f"Order {oid} is '{order['status']}'. Only delivered orders can be returned.",
        }

    if not order["is_returnable"]:
        return {
            "eligible": False,
            "order_id": oid,
            "reason": f"{order['product_name']} is a non-returnable item as per our return policy.",
        }

    days = order["days_since_delivery"]
    if days is None or days > RETURN_WINDOW_DAYS:
        return {
            "eligible": False,
            "order_id": oid,
            "reason": (
                f"Order {oid} was delivered {days} days ago. Returns are accepted "
                f"only within {RETURN_WINDOW_DAYS} days of delivery."
            ),
        }

    existing = order["existing_return"]
    if existing and existing["status"] in BLOCKING_RETURN_STATUSES:
        return {
            "eligible": False,
            "order_id": oid,
            "existing_return_id": existing["return_id"],
            "reason": (
                f"A return ({existing['return_id']}) already exists for order {oid} "
                f"with status '{existing['status']}'."
            ),
        }

    return {
        "eligible": True,
        "order_id": oid,
        "product_name": order["product_name"],
        "refund_amount": order["price"],
        "days_left": RETURN_WINDOW_DAYS - days,
        "reason": f"Order {oid} is eligible for return ({RETURN_WINDOW_DAYS - days} day(s) left).",
    }


def _next_return_id(conn: sqlite3.Connection) -> str:
    last = conn.execute(
        "SELECT MAX(CAST(SUBSTR(return_id, 5) AS INTEGER)) FROM returns"
    ).fetchone()[0]
    return f"RET-{(last or 0) + 1:04d}"


def create_return(order_id: str, reason: str, user_id: int | None, role: str) -> dict:
    """Validate input, re-check eligibility, then create a Pending return."""
    try:
        request = ReturnRequest(
            order_id=normalize_order_id(order_id), reason=(reason or "").strip()
        )
    except ValidationError:
        return {
            "success": False,
            "error": "Please provide a valid order ID (like ORD1001) and a short reason for the return.",
        }

    eligibility = check_eligibility(request.order_id, user_id, role)
    if not eligibility["eligible"]:
        return {"success": False, "error": eligibility["reason"]}

    try:
        with get_connection() as conn:
            owner_id = conn.execute(
                "SELECT user_id FROM orders WHERE order_id = ?", (request.order_id,)
            ).fetchone()["user_id"]
            # Final duplicate check inside the same transaction
            duplicate = conn.execute(
                "SELECT return_id FROM returns WHERE order_id = ? AND status IN ('Pending', 'Approved')",
                (request.order_id,),
            ).fetchone()
            if duplicate:
                return {
                    "success": False,
                    "error": f"A return ({duplicate['return_id']}) already exists for this order.",
                }

            return_id = _next_return_id(conn)
            conn.execute(
                "INSERT INTO returns (return_id, order_id, user_id, reason, status, refund_amount)"
                " VALUES (?, ?, ?, ?, 'Pending', ?)",
                (
                    return_id,
                    request.order_id,
                    owner_id,
                    request.reason,
                    eligibility["refund_amount"],
                ),
            )
    except sqlite3.Error:
        return {
            "success": False,
            "error": "Could not create the return right now. Please try again.",
        }

    return {
        "success": True,
        "return_id": return_id,
        "order_id": request.order_id,
        "status": "Pending",
        "refund_amount": eligibility["refund_amount"],
        "next_steps": "Our support team will review the request within 24-48 hours. "
        "Once approved, a pickup is scheduled within 2 business days.",
    }


def get_return_status(return_id: str, user_id: int | None, role: str) -> dict:
    """Get one return. Customers can only see their own returns."""
    return_id = normalize_return_id(return_id)
    if not RETURN_ID_PATTERN.match(return_id):
        return {
            "found": False,
            "error": f"'{return_id}' is not a valid return ID. Return IDs look like RET-0001.",
        }
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT r.return_id, r.order_id, r.user_id, r.reason, r.status, r.refund_amount,"
                " r.admin_note, r.created_at, r.updated_at, o.product_name"
                " FROM returns r JOIN orders o ON o.order_id = r.order_id WHERE r.return_id = ?",
                (return_id,),
            ).fetchone()
    except sqlite3.Error:
        return {
            "found": False,
            "error": "The returns system is temporarily unavailable. Please try again.",
        }

    if row is None or (role != "admin" and row["user_id"] != user_id):
        return {
            "found": False,
            "error": f"No return with ID {return_id} was found on your account.",
        }

    data = dict(row)
    if role != "admin":
        data.pop("user_id", None)
    return {"found": True, "return": data}


# ---------------- Agent tools ----------------
@tool
def return_eligibility(order_id: str, config: RunnableConfig) -> str:
    """Check whether an order can be returned (delivered, returnable item, within the
    return window, no existing return). Use this BEFORE asking for a return reason.
    """
    user_id, role = get_current_user(config)
    result = check_eligibility(order_id, user_id, role)
    log_tool_call(user_id, "return_eligibility", {"order_id": order_id}, result, True)
    return to_json(result)


@tool
def create_return_request(order_id: str, reason: str, config: RunnableConfig) -> str:
    """Create a return request for a delivered order. Only call this after the user has
    given BOTH the order ID and the reason for the return. Never invent a reason.
    """
    user_id, role = get_current_user(config)
    result = create_return(order_id, reason, user_id, role)
    log_tool_call(
        user_id,
        "create_return_request",
        {"order_id": order_id, "reason": reason},
        result,
        result["success"],
    )
    return to_json(result)


@tool
def return_status(return_id: str, config: RunnableConfig) -> str:
    """Get the status (Pending, Approved or Rejected), refund amount and admin note of a
    return. Use this when the user gives a return ID like RET-0001.
    """
    user_id, role = get_current_user(config)
    result = get_return_status(return_id, user_id, role)
    log_tool_call(
        user_id, "return_status", {"return_id": return_id}, result, result["found"]
    )
    return to_json(result)
