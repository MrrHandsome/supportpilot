"""Tests for admin return review rules."""

from db.admin_queries import get_summary, review_return
from tests.conftest import ADMIN, PRIYA


def test_admin_can_approve_pending_return():
    result = review_return("RET-0001", "Approved", "Looks fine", ADMIN[0])
    assert result["success"] is True


def test_cannot_review_twice():
    review_return("RET-0001", "Approved", "", ADMIN[0])
    result = review_return("RET-0001", "Rejected", "Changed decision", ADMIN[0])
    assert result["success"] is False
    assert "already Approved" in result["error"]


def test_reject_needs_a_reason():
    assert review_return("RET-0001", "Rejected", "", ADMIN[0])["success"] is False


def test_customer_cannot_review():
    result = review_return("RET-0001", "Approved", "", PRIYA[0])
    assert result["success"] is False
    assert "Only admins" in result["error"]


def test_summary_counts():
    summary = get_summary()
    assert summary["total_orders"] == 100
    assert summary["pending_returns"] >= 1
