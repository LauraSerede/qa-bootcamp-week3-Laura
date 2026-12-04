import pytest

# Each rule's query returns the rows that break it. They're module constants so that
# test_capstone_db.py can self-check these exact queries on an in-memory database.

# Rule 1: Every order belongs to a customer that exists.
RULE_1_SQL = """
    SELECT o.*
    FROM orders o
    LEFT JOIN customers c ON c.id = o.customer_id
    WHERE c.id IS NULL;
"""

# Rule 2: No two customers share an email address.
RULE_2_SQL = """
    SELECT email, COUNT(*) AS customers_with_email
    FROM customers
    GROUP BY email
    HAVING COUNT(*) > 1;
"""

# Rule 3: Every order item has a quantity of at least 1.
RULE_3_SQL = """
    SELECT *
    FROM order_items
    WHERE quantity < 1 OR quantity IS NULL;
"""

# Rule 5: Every order has at least one item.
RULE_5_SQL = """
    SELECT o.*
    FROM orders o
    LEFT JOIN order_items oi ON oi.order_id = o.id
    WHERE oi.id IS NULL;
"""


@pytest.mark.xfail(strict=True, reason="Defect: orders 1, 24 and 48 point to customers 9003, 9002 and 9001, which don't exist. Found by Rule 1's query on shop.db (Day 12)")
def test_every_order_has_a_customer(db):
    rows = db.execute(RULE_1_SQL).fetchall()

    assert rows == [], f"{len(rows)} orders have no matching customer: {rows}"


@pytest.mark.xfail(strict=True, reason="Defect: faraji.bello@example.com is used by customers 10 and 29, neema.achola@example.com by 6 and 22. Found by Rule 2's query on shop.db (Day 12)")
def test_no_two_customers_share_an_email(db):
    rows = db.execute(RULE_2_SQL).fetchall()

    assert rows == [], f"{len(rows)} email addresses are shared by more than one customer: {rows}"


@pytest.mark.xfail(strict=True, reason="Defect: order items 77 and 135 have quantity 0, items 110 and 130 have -2 and -1. Found by Rule 3's query on shop.db (Day 12)")
def test_every_order_item_has_a_quantity_of_at_least_1(db):
    rows = db.execute(RULE_3_SQL).fetchall()

    assert rows == [], f"{len(rows)} order items have a quantity below 1 or no quantity: {rows}"


@pytest.mark.xfail(strict=True, reason="Defect: orders 11 (shipped) and 36 (pending) have no order items. Found by Rule 5's query on shop.db (Day 12)")
def test_every_order_has_at_least_one_item(db):
    rows = db.execute(RULE_5_SQL).fetchall()

    assert rows == [], f"{len(rows)} orders have no items: {rows}"
