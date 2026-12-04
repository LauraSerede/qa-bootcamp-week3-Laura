-- Rule 1: Every order belongs to a customer that exists.
SELECT o.*
FROM orders o
LEFT JOIN customers c ON c.id = o.customer_id
WHERE c.id IS NULL;

-- Rule 1 impact (why it's High): how many orders survive a normal join to customers.
-- Returns 57 of 60, so 3 orders (1, 24 and 48) silently vanish from any report
-- that joins orders to customers.
SELECT COUNT(*) AS orders_in_joined_reports,
       (SELECT COUNT(*) FROM orders) AS all_orders
FROM orders o
JOIN customers c ON c.id = o.customer_id;

-- Rule 2: No two customers share an email address.
SELECT email, COUNT(*) AS customers_with_email
FROM customers
GROUP BY email
HAVING COUNT(*) > 1;

-- Rule 3: Every order item has a quantity of at least 1.
SELECT *
FROM order_items
WHERE quantity < 1 OR quantity IS NULL;

-- Rule 4: No product has negative stock.
SELECT *
FROM products
WHERE stock < 0;

-- Rule 5: Every order has at least one item.
SELECT o.*
FROM orders o
LEFT JOIN order_items oi ON oi.order_id = o.id
WHERE oi.id IS NULL;

-- Stretch: an order's total equals the sum of quantity * unit_price over its items.
SELECT o.id, o.total, SUM(oi.quantity * oi.unit_price) AS items_total
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
GROUP BY o.id, o.total
HAVING ROUND(o.total, 2) <> ROUND(SUM(oi.quantity * oi.unit_price), 2);