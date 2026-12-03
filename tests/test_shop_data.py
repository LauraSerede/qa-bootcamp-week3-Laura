def test_every_order_has_a_customer(db):
    # Rule 1: Every order belongs to a customer that exists.
    rows = db.execute("""
        SELECT o.*
        FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        WHERE c.id IS NULL;
    """).fetchall()

    assert rows == [], f"{len(rows)} orders have no matching customer: {rows}"


def test_no_two_customers_share_an_email(db):
    # Rule 2: No two customers share an email address.
    rows = db.execute("""
        SELECT email, COUNT(*) AS customers_with_email
        FROM customers
        GROUP BY email
        HAVING COUNT(*) > 1;
    """).fetchall()

    assert rows == [], f"{len(rows)} email addresses are shared by more than one customer: {rows}"


def test_every_order_item_has_a_quantity_of_at_least_1(db):
    # Rule 3: Every order item has a quantity of at least 1.
    rows = db.execute("""
        SELECT *
        FROM order_items
        WHERE quantity < 1 OR quantity IS NULL;
    """).fetchall()

    assert rows == [], f"{len(rows)} order items have a quantity below 1 or no quantity: {rows}"


def test_every_order_has_at_least_one_item(db):
    # Rule 5: Every order has at least one item.
    rows = db.execute("""
        SELECT o.*
        FROM orders o
        LEFT JOIN order_items oi ON oi.order_id = o.id
        WHERE oi.id IS NULL;
    """).fetchall()

    assert rows == [], f"{len(rows)} orders have no items: {rows}"
