"""Tests for return validation rules and access control."""

from tests.conftest import ADMIN, ANANYA, ARJUN, PRIYA, RAHUL
from tools.order_tools import lookup_order
from tools.return_tools import check_eligibility, create_return, get_return_status


# ---------- Access control ----------
def test_customer_sees_own_order():
    assert lookup_order("ORD1001", *PRIYA)["found"] is True


def test_customer_cannot_see_other_customers_order():
    assert lookup_order("ORD1004", *PRIYA)["found"] is False


def test_admin_sees_any_order():
    assert lookup_order("ORD1004", *ADMIN)["found"] is True


# ---------- Eligibility rules ----------
def test_eligible_delivered_order():
    assert check_eligibility("ORD1001", *PRIYA)["eligible"] is True


def test_last_day_of_window_is_eligible():
    assert check_eligibility("ORD1012", *ARJUN)["eligible"] is True


def test_window_expired():
    result = check_eligibility("ORD1002", *PRIYA)
    assert result["eligible"] is False
    assert "within 7 days" in result["reason"]


def test_not_delivered_yet():
    assert check_eligibility("ORD1003", *PRIYA)["eligible"] is False


def test_non_returnable_item():
    result = check_eligibility("ORD1005", *RAHUL)
    assert result["eligible"] is False
    assert "non-returnable" in result["reason"]


def test_existing_pending_return_blocks_new_one():
    result = check_eligibility("ORD1007", *ANANYA)
    assert result["eligible"] is False
    assert result["existing_return_id"] == "RET-0001"


# ---------- Creating returns ----------
def test_create_return_success_then_duplicate_blocked():
    first = create_return("ORD1001", "Sound quality is poor", *PRIYA)
    assert first["success"] is True
    assert first["return_id"].startswith("RET-")

    second = create_return("ORD1001", "Trying again", *PRIYA)
    assert second["success"] is False
    assert "already exists" in second["error"]


def test_create_return_needs_reason():
    assert create_return("ORD1001", "", *PRIYA)["success"] is False


def test_customer_cannot_return_other_customers_order():
    assert create_return("ORD1004", "Not mine", *PRIYA)["success"] is False


# ---------- Return status ----------
def test_return_status_own_return():
    result = get_return_status("ret0002", *ARJUN)  # messy input is normalised
    assert result["found"] is True
    assert result["return"]["status"] == "Approved"


def test_return_status_other_customers_return_hidden():
    assert get_return_status("RET-0002", *PRIYA)["found"] is False
