"""Single list of all tools available to the SupportPilot agent."""

from tools.order_tools import my_recent_orders, order_lookup
from tools.policy_tools import policy_search
from tools.return_tools import create_return_request, return_eligibility, return_status

ALL_TOOLS = [
    order_lookup,
    my_recent_orders,
    return_eligibility,
    create_return_request,
    return_status,
    policy_search,
]
