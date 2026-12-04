"""Capstone, area B: data integrity rules for data/shop.db.

Source for every expected result: the rules I wrote in docs/capstone-design-notes.md,
before writing these tests. Each query returns the rows that break its rule, so the
expected result is always no rows. Rules 1, 2, 3 and 5 are in test_shop_data.py
(their queries are self-checked here too).

shop.db is only ever opened read-only (the `db` fixture). The self-check tests use a
separate in-memory database, so they never touch shop.db.
"""
import sqlite3

import pytest

from test_shop_data import RULE_1_SQL, RULE_2_SQL, RULE_3_SQL, RULE_5_SQL

RULES = {
    "R4_no_negative_stock": (
        "No product has negative stock",
        "SELECT id, name, stock FROM products WHERE stock < 0",
    ),
    "R6_item_product_exists": (
        "Every order item points to a product that exists",
        """SELECT oi.* FROM order_items oi
           LEFT JOIN products p ON p.id = oi.product_id
           WHERE p.id IS NULL""",
    ),
    "R7_item_order_exists": (
        "Every order item points to an order that exists",
        """SELECT oi.* FROM order_items oi
           LEFT JOIN orders o ON o.id = oi.order_id
           WHERE o.id IS NULL""",
    ),
    "R8_status_allowed": (
        "Order status is one of pending, shipped, delivered, cancelled",
        """SELECT id, status FROM orders
           WHERE status IS NULL
              OR status NOT IN ('pending', 'shipped', 'delivered', 'cancelled')""",
    ),
    "R9_total_matches_items": (
        "An order's total equals the sum of quantity x unit price over its items",
        # Compared with a half-cent tolerance, because float sums like
        # 18.99 + 13.25 = 32.239999999999995 are not exactly 32.24.
        """SELECT o.id, o.total, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS items_total
           FROM orders o
           JOIN order_items oi ON oi.order_id = o.id
           GROUP BY o.id, o.total
           HAVING ABS(o.total - SUM(oi.quantity * oi.unit_price)) >= 0.005""",
    ),
    "R10_prices_positive": (
        "Every product price and every order-item unit price is greater than 0",
        """SELECT 'product' AS source, id, price FROM products WHERE price IS NULL OR price <= 0
           UNION ALL
           SELECT 'order_item', id, unit_price FROM order_items WHERE unit_price IS NULL OR unit_price <= 0""",
    ),
    "R11_order_not_before_customer": (
        "An order isn't created before its customer's account",
        """SELECT o.id AS order_id, o.created_at AS ordered, c.id AS customer_id, c.created_at AS joined
           FROM orders o
           JOIN customers c ON c.id = o.customer_id
           WHERE o.created_at < c.created_at""",
    ),
    "R12_email_unique_ignoring_case": (
        "No two customers share an email when compared case-insensitively",
        # Only case-variant groups, so exact duplicates (Rule 2) aren't counted twice.
        """SELECT LOWER(TRIM(email)) AS email, GROUP_CONCAT(id) AS customer_ids
           FROM customers
           GROUP BY LOWER(TRIM(email))
           HAVING COUNT(DISTINCT email) > 1""",
    ),
}

# Known defects in shop.db: strict, so the test fails loudly if the data is ever fixed.
KNOWN_DEFECTS = {
    "R9_total_matches_items": (
        "Defect: order 57 has total 477.90 but its items sum to 467.90 (exactly 10.00 more); "
        "its unit prices match the catalogue, so the stored total is wrong. Found by Rule 9's query, "
        "then confirmed with read-only queries comparing every order's total to its items"
    ),
}


def rule_params():
    for rule_id, (description, sql) in RULES.items():
        marks = []
        if rule_id in KNOWN_DEFECTS:
            marks.append(pytest.mark.xfail(strict=True, reason=KNOWN_DEFECTS[rule_id]))
        yield pytest.param(description, sql, id=rule_id, marks=marks)


@pytest.mark.parametrize("description, sql", rule_params())
def test_shop_db_follows_rule(db, description, sql):
    rows = db.execute(sql).fetchall()

    assert rows == [], f"{description}: {len(rows)} row(s) break it: {rows}"


# --- Self-check: can each query actually find a violation? -------------------------
# Guards against a query that can never return a row (for example "= NULL" in place
# of "IS NULL"), which would make its shop.db test pass on any data. Covers all twelve
# rules: the Day 13 queries are imported from test_shop_data.py, so these are the exact
# queries that run against shop.db, not copies.

SELF_CHECKED = {
    "R1_order_customer_exists": RULE_1_SQL,
    "R2_email_unique": RULE_2_SQL,
    "R3_quantity_at_least_1": RULE_3_SQL,
    "R5_order_has_items": RULE_5_SQL,
    **{rule_id: sql for rule_id, (description, sql) in RULES.items()},
}

CLEAN_DATA = [
    "INSERT INTO customers VALUES (1, 'Ana', 'ana@example.com', 'Kenya', '2025-01-01 10:00:00')",
    "INSERT INTO customers VALUES (2, 'Ben', 'ben@example.com', 'Uganda', '2025-02-01 10:00:00')",
    "INSERT INTO products VALUES (1, 'Hammer', 'Hand Tools', 18.99, 5)",
    "INSERT INTO products VALUES (2, 'Tape', 'Hand Tools', 13.25, 0)",  # 0 stock is allowed
    # 18.99 + 13.25 is 32.239999999999995 in floats: R9 must still accept 32.24.
    "INSERT INTO orders VALUES (1, 1, 'delivered', '2025-03-01 10:00:00', 32.24)",
    "INSERT INTO order_items VALUES (1, 1, 1, 1, 18.99)",
    "INSERT INTO order_items VALUES (2, 1, 2, 1, 13.25)",
]

# One planted violation per rule. Each must make its rule's query return exactly one row.
PLANTED = {
    "R1_order_customer_exists": "INSERT INTO orders VALUES (2, 99, 'pending', '2025-03-02 10:00:00', 18.99)",
    "R2_email_unique": "INSERT INTO customers VALUES (3, 'Ana Copy', 'ana@example.com', 'Kenya', '2025-01-02 10:00:00')",
    "R3_quantity_at_least_1": "UPDATE order_items SET quantity = 0 WHERE id = 2",
    "R5_order_has_items": "INSERT INTO orders VALUES (2, 1, 'pending', '2025-03-02 10:00:00', 0.0)",
    "R4_no_negative_stock": "UPDATE products SET stock = -1 WHERE id = 2",
    "R6_item_product_exists": "INSERT INTO order_items VALUES (3, 1, 99, 1, 5.0)",
    "R7_item_order_exists": "INSERT INTO order_items VALUES (3, 99, 1, 1, 18.99)",
    "R8_status_allowed": "UPDATE orders SET status = 'Delivered' WHERE id = 1",
    "R9_total_matches_items": "UPDATE orders SET total = 40.00 WHERE id = 1",
    "R10_prices_positive": "UPDATE products SET price = 0 WHERE id = 1",
    "R11_order_not_before_customer": "UPDATE orders SET created_at = '2024-12-31 23:59:59' WHERE id = 1",
    "R12_email_unique_ignoring_case": (
        "INSERT INTO customers VALUES (3, 'Ana Two', 'ANA@example.com', 'Kenya', '2025-01-02 10:00:00')"
    ),
}


@pytest.fixture
def clean_db(db):
    """An in-memory copy of shop.db's schema, filled with data that follows every rule."""
    schema = [sql for (sql,) in db.execute("SELECT sql FROM sqlite_master WHERE type = 'table'")]
    memory = sqlite3.connect(":memory:")
    for statement in schema + CLEAN_DATA:
        memory.execute(statement)
    yield memory
    memory.close()


@pytest.mark.parametrize("rule_id", SELF_CHECKED)
def test_rule_accepts_clean_data(clean_db, rule_id):
    rows = clean_db.execute(SELF_CHECKED[rule_id]).fetchall()

    assert rows == [], f"{rule_id} flags data that follows the rule: {rows}"


@pytest.mark.parametrize("rule_id", SELF_CHECKED)
def test_rule_finds_a_planted_violation(clean_db, rule_id):
    clean_db.execute(PLANTED[rule_id])

    rows = clean_db.execute(SELF_CHECKED[rule_id]).fetchall()

    assert len(rows) == 1, f"{rule_id} should find the planted row, found {rows}"
