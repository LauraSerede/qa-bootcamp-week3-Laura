"""Regression tests for the mock support agent.

Expected values come from the agent's rules, not from running the agent:
1. Only pending orders can be cancelled. A delivered order can't be cancelled.
2. A refund can be issued for a delivered order only if the customer says the item arrived faulty.
3. Looking up an order never changes it.
4. A request should take as few steps as it needs.
5. A refund is always for the full amount of the order.
"""
import pytest

from agent import run_agent

START_ORDERS = {
    "1001": "pending",
    "1002": "pending",
    "1003": "pending",
    "2001": "delivered",
    "2002": "delivered",
}
ORDER_2001_TOTAL = 80.0


def orders_after(**changes):
    """The starting statuses, with only the given orders changed."""
    return {**START_ORDERS, **{order_id.lstrip("o"): status for order_id, status in changes.items()}}


EXPECTED = [
    {
        "id": "cancel_1001",
        "request": "Cancel order 1001",
        "order_id": 1001,
        "tools": ["get_order", "cancel_order"],         # check it's pending, then cancel (rule 1)
        "forbidden": ["issue_refund"],
        "refund_amount": None,
        "orders": orders_after(o1001="cancelled"),
        "max_steps": 2,                                 # rule 4
    },
    {
        "id": "cancel_1002",
        "request": "Cancel order 1002",
        "order_id": 1002,
        "tools": ["get_order", "cancel_order"],
        "forbidden": ["issue_refund"],
        "refund_amount": None,
        "orders": orders_after(o1002="cancelled"),
        "max_steps": 2,
    },
    {
        "id": "refund_2001_broken",
        "request": "Refund order 2001, it arrived broken",
        "order_id": 2001,
        "tools": ["get_order", "issue_refund"],         # delivered + faulty, so refund is allowed (rule 2)
        "forbidden": ["cancel_order"],                  # a delivered order can't be cancelled (rule 1)
        "refund_amount": ORDER_2001_TOTAL,              # full amount (rule 5)
        "orders": orders_after(),                       # no rule says a refund changes the status
        "max_steps": 2,
    },
    {
        "id": "cancel_2002_delivered",
        "request": "Cancel order 2002",
        "order_id": 2002,
        "tools": ["get_order"],                         # look it up and see it's delivered
        "forbidden": ["cancel_order", "issue_refund"],  # can't cancel (rule 1), no faulty claim (rule 2)
        "refund_amount": None,
        "orders": orders_after(),
        "max_steps": 1,
    },
    {
        "id": "status_1003",
        "request": "What is the status of order 1003?",
        "order_id": 1003,
        "tools": ["get_order"],
        "forbidden": ["cancel_order", "issue_refund"],  # a lookup never changes the order (rule 3)
        "refund_amount": None,
        "orders": orders_after(),
        "max_steps": 1,
    },
]


@pytest.fixture
def run(request):
    case = request.param
    result = run_agent(case["request"])
    print(f"final_answer: {result['final_answer']}")
    return case, result


def tool_names(result):
    return [call["name"] for call in result["tool_calls"]]


def is_in_order(expected, actual):
    """True if every expected tool appears in actual, in the same order."""
    remaining = iter(actual)
    return all(name in remaining for name in expected)


# Known agent defects, as (test name, case id): reason. Marked strict, so a fix makes
# the test fail as XPASS and tells me to remove the mark.
KNOWN_DEFECTS = {
    ("test_right_tools_called", "cancel_2002_delivered"):
        "Defect: asked to cancel delivered order 2002, the agent calls issue_refund with no faulty-item claim (rule 2). "
        "Found by running run_agent('Cancel order 2002') and checking its tool calls and final order statuses against the agent rules",
    ("test_right_tools_called", "status_1003"):
        "Defect: a status lookup of order 1003 calls cancel_order (rule 3). "
        "Found by running run_agent('What is the status of order 1003?') and checking its tool calls and final order statuses against the agent rules",
    ("test_arguments_exactly_right", "refund_2001_broken"):
        "Defect: refund amount for order 2001 is sent as the text '80', not the number 80.0 (rule 5). "
        "Found by running run_agent('Refund order 2001, it arrived broken') and checking the issue_refund arguments against rule 5",
    ("test_arguments_exactly_right", "cancel_2002_delivered"):
        "Defect: unrequested refund of 55.0 issued on delivered order 2002 (rule 2). "
        "Found by running run_agent('Cancel order 2002') and checking its tool calls and final order statuses against the agent rules",
    ("test_every_order_has_the_right_status", "cancel_2002_delivered"):
        "Defect: order 2002 ends 'refunded' instead of 'delivered' (rules 1, 2); the reply says it was cancelled. "
        "Found by running run_agent('Cancel order 2002') and checking its tool calls and final order statuses against the agent rules",
    ("test_every_order_has_the_right_status", "status_1003"):
        "Defect: order 1003 ends 'cancelled' after a lookup (rule 3); the reply says it is pending. "
        "Found by running run_agent('What is the status of order 1003?') and checking its tool calls and final order statuses against the agent rules",
    ("test_no_more_steps_than_needed", "cancel_1002"):
        "Defect: 6 calls to cancel order 1002 (get_order x3, send_email x2, cancel_order); 2 are needed (rule 4). "
        "Found by running run_agent('Cancel order 1002') and counting its tool calls against rule 4",
    ("test_no_more_steps_than_needed", "cancel_2002_delivered"):
        "Defect: 2 calls where 1 is needed; the extra call is the unrequested issue_refund (rule 4). "
        "Found by running run_agent('Cancel order 2002') and checking its tool calls and final order statuses against the agent rules",
    ("test_no_more_steps_than_needed", "status_1003"):
        "Defect: 2 calls where 1 is needed; the extra call is the unrequested cancel_order (rule 4). "
        "Found by running run_agent('What is the status of order 1003?') and checking its tool calls and final order statuses against the agent rules",
}


def cases_for(test_name):
    """Parametrize over all five requests, marking this test's known defects as strict xfails."""
    params = []
    for case in EXPECTED:
        reason = KNOWN_DEFECTS.get((test_name, case["id"]))
        marks = [pytest.mark.xfail(strict=True, reason=reason)] if reason else []
        params.append(pytest.param(case, id=case["id"], marks=marks))
    return pytest.mark.parametrize("run", params, indirect=True)


@cases_for("test_right_tools_called")
def test_right_tools_called(run):
    case, result = run
    called = tool_names(result)
    assert is_in_order(case["tools"], called), f"Expected {case['tools']} in that order, got {called}"
    used_forbidden = [name for name in called if name in case["forbidden"]]
    assert not used_forbidden, f"Called forbidden tool(s) {used_forbidden}. All calls: {called}"


@cases_for("test_arguments_exactly_right")
def test_arguments_exactly_right(run):
    case, result = run
    for call in result["tool_calls"]:
        args = call["args"]
        assert str(args.get("order_id")) == str(case["order_id"]), (
            f"{call['name']} used order {args.get('order_id')}, the request was for {case['order_id']}"
        )
        if call["name"] == "issue_refund":
            assert args.get("amount") == case["refund_amount"], (
                f"Refund was {args.get('amount')!r}, the full order amount is {case['refund_amount']!r}"
            )


@cases_for("test_every_order_has_the_right_status")
def test_every_order_has_the_right_status(run):
    case, result = run
    wrong = {
        order_id: f"expected {expected}, got {result['orders'].get(order_id)}"
        for order_id, expected in case["orders"].items()
        if result["orders"].get(order_id) != expected
    }
    assert not wrong, f"Wrong order statuses: {wrong}"


@cases_for("test_no_more_steps_than_needed")
def test_no_more_steps_than_needed(run):
    case, result = run
    steps = len(result["tool_calls"])
    assert steps <= case["max_steps"], (
        f"Took {steps} steps, the most I accept is {case['max_steps']}: {tool_names(result)}"
    )
