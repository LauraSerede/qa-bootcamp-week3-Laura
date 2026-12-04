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


parametrize_cases = pytest.mark.parametrize(
    "run", EXPECTED, ids=[case["id"] for case in EXPECTED], indirect=True
)


@parametrize_cases
def test_right_tools_called(run):
    case, result = run
    called = tool_names(result)
    assert is_in_order(case["tools"], called), f"Expected {case['tools']} in that order, got {called}"
    used_forbidden = [name for name in called if name in case["forbidden"]]
    assert not used_forbidden, f"Called forbidden tool(s) {used_forbidden}. All calls: {called}"


@parametrize_cases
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


@parametrize_cases
def test_every_order_has_the_right_status(run):
    case, result = run
    wrong = {
        order_id: f"expected {expected}, got {result['orders'].get(order_id)}"
        for order_id, expected in case["orders"].items()
        if result["orders"].get(order_id) != expected
    }
    assert not wrong, f"Wrong order statuses: {wrong}"


@parametrize_cases
def test_no_more_steps_than_needed(run):
    case, result = run
    steps = len(result["tool_calls"])
    assert steps <= case["max_steps"], (
        f"Took {steps} steps, the most I accept is {case['max_steps']}: {tool_names(result)}"
    )
