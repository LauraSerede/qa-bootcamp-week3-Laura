# Week 3 Capstone: area choices and test design notes

Written before any capstone test code.

## Area choices

| Area | Chosen? | Reason |
|---|---|---|
| **A. Toolshop API** | Yes | It has a written specification (the OpenAPI documentation), so every expected result can point to a documented endpoint, field or status code. It is also the only area where the tests must create and clean up their own data, which is the skill I've practised least. |
| **B. Shop database** | Yes | The tables have no foreign keys and no CHECK constraints, so the database enforces almost nothing itself. Day 12 showed it already contains broken data, and only four of my rules are automated so far. Read-only SQL checks are also fast and deterministic, which makes them reliable in CI. |
| **C. AI features** | No | I covered both AI features on Day 14 (20 parametrized agent checks, plus chatbot rule experiments), so repeating them would add little new coverage. The chatbot is also non-deterministic (a good answer to question 1 only about 70% of the time), so each check needs many runs and a pass threshold. That makes a stable pass/fail signal in a one-day capstone harder to get than in A or B. |

---

## Area A: Toolshop API

**Specification:** the Toolshop OpenAPI document at `https://api.practicesoftwaretesting.com/docs?api-docs.json`, cart endpoints:

- `POST /carts`: create a cart. Responds `201` with `{ "id": ... }`.
- `POST /carts/{id}`: add an item. The body requires `product_id` (string) and `quantity` (integer). Responds `200` with `result: "item added or updated"`, and lists `404` and `422` as error responses.
- `GET /carts/{cartId}`: responds `200`, or `404`.
- `PUT /carts/{cartId}/product/quantity`: update the quantity. Same required body as adding an item. Responds `200` or `422`.
- `DELETE /carts/{cartId}/product/{productId}`: responds `204`.
- `DELETE /carts/{cartId}`: responds `204`, or `404`.

### What I will test

| # | Test | Risk it covers (the defect it would catch) | Expected result | Source |
|---|---|---|---|---|
| A1 | Added item has the quantity I sent | The cart stores the wrong product or quantity, or the API reports success without saving anything | Add product P with quantity 3, then `GET` the cart: it contains P with quantity 3 | `POST /carts/{id}` body (`product_id`, `quantity`), `200` response |
| A2 | Invalid add-item payloads are rejected (**parametrized**): missing `product_id`, missing `quantity`, `quantity` as text (`"two"`), `quantity` as a decimal (`1.5`) | Bad input is accepted and stored in the cart | `422` for each case, and the cart is still empty afterwards | `required: [product_id, quantity]`, `quantity` type `integer`, `422` listed |
| A3 | Updating the quantity replaces it | The update adds to the old quantity (2 + 5 = 7) or creates a second line for the same product | Add P × 2, `PUT` quantity 5: `200`, and the cart has one line for P with quantity 5 | `PUT /carts/{cartId}/product/quantity` ("Update quantity of item in cart") |
| A4 | A removed product is gone from the cart | The delete reports success but the item stays | Add P, `DELETE /carts/{c}/product/{P}`: `204`, and P is no longer in the cart | `DELETE /carts/{cartId}/product/{productId}` → `204` |
| A5 | A deleted cart can't be retrieved | Deleted carts stay in the system, which would also mean my fixtures' cleanup doesn't work | `GET` returns `200` before the delete. `DELETE` returns `204`. `GET` then returns `404` | `DELETE /carts/{cartId}` → `204`, and `GET /carts/{cartId}` lists `404` |
| A6 | Unknown cart id returns 404 | A missing resource returns a 500 server error or an empty `200` instead of "not found" | `GET /carts/<an id that was never created>` returns `404` | `GET /carts/{cartId}` lists `404`, read with standard HTTP meaning |

**Deliberately not tested: `quantity` of 0 or a negative number.** The spec gives `quantity` no minimum, so there is no documented expected result. I'm logging this as a gap in the specification and not guessing an answer.

**Known spec weakness:** the `CartResponse` schema only documents `id`, not `cart_items`. My expected *values* (product id, quantity) come from what my own test sent. Only the *field names* inside `cart_items` come from the response itself, and I'll mention this in the README.

### Test data

- **A fresh cart for every test.** A fixture creates it with `POST /carts`, and its teardown deletes it with `DELETE /carts/{id}`, which runs even if the test fails. No test reads another test's cart.
- **A5 creates and deletes its own cart inline,** because deleting the cart is the behaviour under test. It doesn't use the fixture's cart.
- **A product that the API lists as `in_stock: true` and `is_rental: false`,** looked up at run time from `GET /products`. Products are shared seed data that I can't create without admin access, so I only read them. I don't hard-code an id, because the demo data can be reset.
- **For A6,** an id generated at run time (for example a random ULID-style string), so it can't match a real cart by accident.
- **Every request sends `Accept: application/json`** (see below).

### One way a test could pass when it should fail

**A5 checks only that `GET` returns `404` after the delete.** A typo in the URL (`/cart/` instead of `/carts/`) would also return `404`, so the test would pass even if the delete did nothing.

*Guard:* the same test first checks that `GET` on the same URL returns `200` with the right id before the delete (a positive control). Then the later `404` can only mean the delete worked.

The same applies to A1. Checking only that the product id is in the cart (like the Day 13 test) would pass even if quantity 3 were stored as 1, which is why A1 also checks the quantity.

### One way a test could fail when it should pass

**Without the `Accept: application/json` header, the API answers validation errors with `404` instead of `422`** (I found this on Day 13). A2 would then fail even though the API validates correctly.

Other causes outside the code under test:

- The public demo environment is shared. It can be reset, rate-limit requests (`429`) or be offline, so a network error is not a defect.
- If the first product happens to be out of stock, adding it may be refused. That's why the test data picks an in-stock product.

---

## Area B: Shop database (`data/shop.db`)

**Source for expected results:** the data integrity rules below, which I wrote myself. Each rule is a SQL query that returns the rows that break it, so the expected result is always **no rows**. The database is opened read-only (`mode=ro`), as the existing `db` fixture already does.

### What I will test

Tuesday's rules (1, 2, 3 and 5 are already automated):

| # | Rule | Defect it would catch |
|---|---|---|
| 1 | Every order belongs to a customer that exists | Orphan orders that can't be invoiced or shipped |
| 2 | No two customers share an email address | Duplicate accounts, so a login or password reset goes to the wrong person |
| 3 | Every order item has a quantity of at least 1 | Zero or negative lines that distort totals and stock |
| 4 | No product has negative stock | Overselling: stock was taken that didn't exist (in the SQL but not yet tested) |
| 5 | Every order has at least one item | Empty orders that charge for nothing |

New rules I've defined:

| # | Rule | Why it should always be true | Defect it would catch |
|---|---|---|---|
| 6 | Every order item points to a product that exists | An order line must name a real product | Lines for deleted or unknown products, which can't be fulfilled |
| 7 | Every order item points to an order that exists | A line can't exist outside an order | Orphan lines left behind when an order was deleted |
| 8 | Order status is one of `pending`, `shipped`, `delivered`, `cancelled` | An order moves through pending → shipped → delivered, or is cancelled. The support agent's rules use the same status names | Typos or unknown statuses (`Delivered`, `refunded`, `''`) that filters and reports would silently skip |
| 9 | An order's total equals the sum of quantity × unit price over its items, rounded to 2 decimals | The total is what the customer pays, so it must match the lines | Over- or under-charging (Day 12 stretch query, not yet automated) |
| 10 | Every product price and every order-item unit price is greater than 0 | The shop doesn't sell items for free or at a negative price | Pricing errors that give products away |
| 11 | An order isn't created before its customer's account | You need an account to order | Orders attached to the wrong customer, or bad timestamps |
| 12 | No two customers share an email when compared case-insensitively | `Ana@x.com` and `ana@x.com` are the same inbox | Duplicates that Rule 2's exact match misses |

**Rule I considered and rejected:** "an order item's unit price equals the product's current price". Prices change over time, and the order line should keep the price paid on the day. That rule would flag correct data, so I'm not adding it.

**Use of `parametrize`:** rules 4 and 6–12 run as one test parametrized over `(rule id, description, SQL)`, with each rule shown as its own test id. Each case is a different rule and so a different risk, not the same scenario twice.

### Test data

- **The real `data/shop.db`, read-only.** No inserts, updates or deletes, and the read-only connection makes any accidental write fail.
- **A small in-memory SQLite database, for checking my own queries.** It has the same schema, with one known-good row and one planted violation per rule. A self-check test runs each rule's SQL against it and expects exactly the planted row back. This proves a query *can* find a violation, so a clean result on `shop.db` means something. It never touches `shop.db`.

### One way a test could pass when it should fail

**A rule's SQL is written so that it can never return a row.**

- `WHERE c.id = NULL` instead of `WHERE c.id IS NULL` is always false in SQL, so Rule 1 would pass on any data.
- Rule 3 written as `quantity < 1` alone would miss `NULL` quantities.
- Rule 2's exact match misses case-only duplicates (which is why I added Rule 12).

*Guard:* the in-memory self-check with planted violations. If a query can't find a planted bad row, the self-check fails.

### One way a test could fail when it should pass

**Floating-point arithmetic in Rule 9.** With shop prices, `18.99 + 13.25` comes out as `32.239999999999995` and not `32.24`. A strict `=` comparison would report a correct order as wrong.

*Guard:* compare `ROUND(..., 2)` on both sides (or allow a difference of less than 0.005).

Rule 11 has a similar risk. Timestamps are compared as text, which only works while every timestamp uses the same `YYYY-MM-DD HH:MM:SS` format.

---

## Expected failures

Some tests in both areas are expected to fail, because they expose real defects. That isn't a test bug. On Day 13 the database already broke rules 1, 2, 3 and 5. Each failure will go in the failure table with the rows or responses that broke the rule, and I'll diagnose at least one with evidence.
