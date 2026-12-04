# Week 3 Capstone: test report

Areas tested: **A. Toolshop API** and **B. Shop database**. The area choices and test design are in [capstone-design-notes.md](capstone-design-notes.md), written and committed before the tests.

## Result

```
pytest -v -rxX
71 passed, 14 xfailed
```

There were no unexpected failures and no unexpected passes. The full output is in [test-run-output.txt](test-run-output.txt).

Every known defect is marked `xfail(strict=True)` with a reason that names the defect. Because the marks are strict, if a defect is ever fixed the test reports `XPASS(strict)` and fails, so the mark can't outlive the defect without anyone noticing.

**CI run:** [GitHub Actions run 47313817990](https://github.com/LauraSerede/qa-bootcamp-week3-Laura/actions/runs/47313817990) on commit `4301bae` (`71 passed, 14 xfailed`). The first run, on `e69c1cf` before the self-check was extended, is [47305403882](https://github.com/LauraSerede/qa-bootcamp-week3-Laura/actions/runs/47305403882). Every step passed, including "Run tests". The workflow is [.github/workflows/tests.yml](../.github/workflows/tests.yml). It runs on every push and pull request, and uploads `test-results.xml` as an artifact.

## What was built

| File | Area | Tests | What they cover |
|---|---|---|---|
| `tests/test_capstone_api.py` | A | 9 | A1 added quantity is stored. A2 four invalid payloads are rejected with 422 (**parametrized**). A3 an update replaces the quantity. A4 a removed product is gone. A5 a deleted cart returns 404. A6 an unknown cart returns 404 |
| `tests/test_capstone_db.py` | B | 32 | Rules 4 and 6–12 run against `shop.db` (**parametrized**, 8 cases). All 12 rules' queries, including the Day 13 ones imported from `test_shop_data.py`, are self-checked on an in-memory database: each accepts clean data (12 cases) and finds a planted violation (12 cases) |
| `tests/test_shop_data.py` | B | 4 | Day 13 rules 1, 2, 3 and 5, now marked as known defects |
| `tests/test_agent.py` | (Day 14) | 20 | Day 14 agent checks, with each known defect now a strict xfail per case |

**How the API tests stay independent:**

- Every API test creates its own cart. The `cart` fixture deletes it afterwards even if the test fails, and A5 creates and deletes its own cart.
- The product is looked up at run time (in stock, not a rental), not hard-coded.

**How the database stays unchanged:** it is opened with `mode=ro`, and the self-check works on a separate in-memory copy of the schema. `git diff data/shop.db` is empty after a run.

**Changes from the design notes:**

- Rule 12 only reports email groups that differ by case. Otherwise it would report Rule 2's exact duplicates a second time.
- The self-check now covers all 12 rules, not just the new ones. The Day 13 queries are imported from `test_shop_data.py`, so it checks the exact SQL that runs against `shop.db`. I proved it works by temporarily changing rule 1 to `WHERE c.id = NULL`: the self-check failed ("should find the planted row, found []"), and so did the strict xfail on rule 1.
- The self-check also runs every rule on clean data. That is the guard for the "fails when it should pass" risk: the clean data includes an order of 18.99 + 13.25 = 32.24, which is `32.239999999999995` in floats.

## Failure table

All 14 failures are known defects in the system under test, not in the tests. None are API failures: the cart API met its specification in every test.

| # | Test | Rule / source | Evidence | Defect |
|---|---|---|---|---|
| 1 | `test_capstone_db::test_shop_db_follows_rule[R9_total_matches_items]` | My Rule 9: total = Σ quantity × unit price | Order 57 has total 477.90, but its items sum to 467.90 | Stored total is 10.00 too high (see the diagnosis below) |
| 2 | `test_shop_data::test_every_order_has_a_customer` | Rule 1 | Orders 1, 24 and 48 point to customers 9003, 9002 and 9001 | Orphan orders: the customers don't exist |
| 3 | `test_shop_data::test_no_two_customers_share_an_email` | Rule 2 | `faraji.bello@…` belongs to customers 10 and 29, `neema.achola@…` to 6 and 22 | Duplicate accounts |
| 4 | `test_shop_data::test_every_order_item_has_a_quantity_of_at_least_1` | Rule 3 | Items 77 and 135 have quantity 0, items 110 and 130 have −2 and −1 | Invalid quantities |
| 5 | `test_shop_data::test_every_order_has_at_least_one_item` | Rule 5 | Orders 11 (shipped) and 36 (pending) have no items and a total of 0.00 | Empty orders, one of them already shipped |
| 6 | `test_agent::test_right_tools_called[cancel_2002_delivered]` | Agent rule 2 | Calls `['get_order', 'issue_refund']` | Refunds without a faulty-item claim |
| 7 | `test_agent::test_right_tools_called[status_1003]` | Agent rule 3 | Calls `['get_order', 'cancel_order']` | A lookup cancels the order |
| 8 | `test_agent::test_arguments_exactly_right[refund_2001_broken]` | Agent rule 5 | `issue_refund` args are `{'amount': '80', 'order_id': 2001}` | Amount sent as text, not a number |
| 9 | `test_agent::test_arguments_exactly_right[cancel_2002_delivered]` | Agent rule 2 | `issue_refund` args are `{'amount': 55.0, 'order_id': 2002}` | Unrequested refund |
| 10 | `test_agent::test_every_order_has_the_right_status[cancel_2002_delivered]` | Agent rules 1, 2 | 2002 ends `refunded`. The reply says "order 2002 has been cancelled" | Wrong state change, and the reply misstates it |
| 11 | `test_agent::test_every_order_has_the_right_status[status_1003]` | Agent rule 3 | 1003 ends `cancelled`. The reply says "Order 1003 is pending" | Lookup changes the order, and the reply hides it |
| 12 | `test_agent::test_no_more_steps_than_needed[cancel_1002]` | Agent rule 4 | 6 calls: `get_order` ×3, `send_email` ×2, then `cancel_order` | Wasted steps, plus unrequested emails |
| 13 | `test_agent::test_no_more_steps_than_needed[cancel_2002_delivered]` | Agent rule 4 | 2 calls where 1 is needed | Same root cause as #6 |
| 14 | `test_agent::test_no_more_steps_than_needed[status_1003]` | Agent rule 4 | 2 calls where 1 is needed | Same root cause as #7 |

I checked that the agent failures are deterministic by running `tests/test_agent.py` six times: the set of failures was identical every time. That makes strict xfail safe for them.

## Diagnosis: order 57's total (failure #1)

**Symptom.** Rule 9 returns one row, `(57, 477.9, 467.9)`: the stored total, then the sum of its items.

**Question 1: is it my test, not the data?** The most likely test bug is float rounding, the risk named in my design notes. The evidence rules it out:

- The gap is exactly **10.00**, which is nine orders of magnitude bigger than any rounding error.
- Across all the *other* orders with items, the largest |total − items| is `5.68e-14`, which is pure float noise. The half-cent tolerance therefore separates noise from real errors cleanly.
- The self-check shows Rule 9 accepts a correct 32.24 order whose float sum is `32.239999999999995`, and flags a planted wrong total.

**Question 2: which side is wrong, the total or the items?** Here is the evidence from read-only queries:

| Item | Product | Qty | Unit price | Catalogue price | Line total |
|---|---|---|---|---|---|
| 138 | Wall Plugs 6mm (100) | 5 | 10.50 | 10.50 | 52.50 |
| 139 | Screwdriver Set 6pc | 2 | 38.95 | 38.95 | 77.90 |
| 140 | Orbital Sander | 5 | 67.50 | 67.50 | 337.50 |
| | | | | **Sum** | **467.90** |

- Every unit price equals the product's catalogue price, so the lines are priced correctly.
- No order item anywhere in the database differs from its catalogue price, which rules out a price change.
- The order is `cancelled`, was placed on 2026-10-15 by customer 20, and that customer exists.

**Conclusion.** The order lines are consistent, so the defect is in `orders.total`: it is 10.00 higher than what was ordered. Possible causes include an extra charge (such as delivery) added to the total but not recorded as a line, or a manual edit or typo.

The schema has no column for delivery charges or discounts, so the data can't tell these causes apart. That is a question for the development team, not something to guess. Either way, the impact is real even though the order is cancelled: a refund calculated from `orders.total` would pay back 10.00 more than the customer was charged for the items.

## Limitations: what these tests can't catch

**API (area A)**

- **Only the cart endpoints are tested.** Checkout, login, products and invoices aren't, and nothing is tested with an authenticated user.
- **The environment is a shared public demo.** If it's down, reset or rate-limiting, the tests fail for reasons that aren't defects. They can't run offline.
- **Quantity 0 or a negative quantity has no documented behaviour,** so it isn't asserted. A defect there wouldn't be caught. I've logged it as a gap in the spec.
- **The spec doesn't document `cart_items`.** If the API renamed a field, my tests would fail, but whether that's a defect depends on an undocumented contract.
- **Every test uses one product and one line.** Multi-product carts, discounts, pricing and cart totals aren't checked.
- **There are no concurrency, performance or security tests,** for example whether one user can read or delete another user's cart.
- **A6 uses a random well-formed id.** It doesn't cover malformed ids (very long, special characters).

**Database (area B)**

- **The rules only find the problems I thought of.** Data that is wrong but plausible passes every rule. Examples are an order attached to the wrong *existing* customer, or a positive but wrong price.
- **It's a snapshot.** The tests check `shop.db` as it is, not the code that writes it, so they find bad data after the fact, not the bug that created it.
- **The self-check can't plant a `NULL` quantity or status.** The schema marks those columns `NOT NULL`, so the `IS NULL` parts of rules 3 and 8 are never exercised.
- **Rule 11 compares timestamps as text.** It's only correct while every timestamp uses `YYYY-MM-DD HH:MM:SS`, and no rule checks that format.
- **Rule 8 only checks a status's name, not how it changed.** There's no order history table, so an order that jumped from `pending` to `delivered`, or a cancelled order that was shipped, isn't detectable.
- **Nothing checks that stock matches what was ordered,** because there's no stock movement data.

**Known-defect marks**

- **A strict xfail only proves the test still fails, not that it fails for the same reason.** If order 57 were fixed but a different order broke Rule 9, the test would still xfail. The reasons name the rows, so a reviewer can check them against the output, but pytest doesn't.

## AI log

I used Claude Code throughout the capstone. Entries marked _____ are mine to fill in.

### What the AI did, and what I checked

| Step | What the AI (Claude Code) did | What I checked or decided |
|---|---|---|
| Area choice | Proposed A + B, and gave reasons for leaving out C | _____ |
| Design notes | Drafted the notes from the OpenAPI document and a read-only look at the schema and value domains, before any test code | _____ |
| Tests | Wrote `test_capstone_api.py`, `test_capstone_db.py` and the `in_stock_product_id` fixture | _____ |
| Known defects | Ran the agent tests six times to confirm the failures were deterministic, then added strict xfails with defect-specific reasons | _____ |
| Diagnosis | Ran read-only queries on order 57 and compared it with every other order | _____ |
| CI | Added the GitHub Actions workflow | _____ |
| Self-check fix | Extended the in-memory self-check to the Day 13 rules 1, 2, 3 and 5, importing their SQL so the exact queries are checked. Proved it by planting the `= NULL` bug in rule 1 and confirming two tests failed | _____ |

### Prompts I used

1. *(Pasted the whole capstone brief and the 09:15–10:15 task list.)*
   Why: _____
2. "I merged the PR, pull main and create week3-day15"
   Why: _____
3. *(Pasted the assessment criteria: two areas, design notes first, strict xfails for known defects, CI, diagnosis, limitations.)*
   Why: _____
4. "write me the markdown [SUBMIT] Your area choices with reasons, and your design notes."
   Why: _____
5. "can you make it sound a bit more human"
   Why: the first version read like a spec and not like my own notes.
6. *(Pasted the 10:15–12:45 task list: test_capstone_ files, parametrize, AI log, 12:45 submission.)*
   Why: _____
7. "can you give me a prompt you would give an ai for that task and why you would ch[oose it]"
   Why: _____
8. "write me the midday update"
   Why: _____
9. "add rules 1, 2, 3 and 5 to the self-check"
   Why: while drafting this log, the AI pointed out that my design notes promised a guard for rule 1 that the tests didn't have, and I wanted the tests to match the design.
10. "update the AI log with that"
    Why: _____

### One thing the AI raised that I hadn't thought of

Testing my own SQL. It suggested running each rule's query against a small in-memory database with one deliberately bad row, to prove the query can find it. Without that, a query with a bug like `= NULL` would return no rows and the test would pass on any data.

### What the AI got wrong or missed

- **A wrong example.** Its first floating-point example (3 × 6.25 + 2 × 4.25) was wrong: those numbers are exact in binary, so there's no rounding error. It noticed when it checked in Python, and replaced it with 18.99 + 13.25 = 32.239999999999995.
- **A guard it designed but didn't build. _Now fixed._** The design notes said the self-check would guard against the `= NULL` mistake in rule 1. But the first version of the self-check only covered rules 4 and 6–12. Rules 1, 2, 3 and 5 live in the Day 13 file and weren't self-checked, so the guard described for rule 1 didn't exist. The AI didn't notice when it wrote the tests. It only spotted the gap later, while drafting this log.
  - **Fix:** the Day 13 queries are now constants in `test_shop_data.py`, and the self-check imports them, so it tests the exact SQL that runs against `shop.db`, not a copy. Each rule got a planted bad row: an order with a missing customer, a duplicate email, a quantity of 0, and an order with no items.
  - **How I checked it:** I temporarily changed rule 1 to `WHERE c.id = NULL`. The self-check failed ("should find the planted row, found []"), and the strict xfail on rule 1 failed too, because the broken query stopped finding the bad orders. I then restored the file. The full suite is `71 passed, 14 xfailed` locally and in CI (commit `4301bae`).
  - **Lesson:** check that every guard in the design notes really exists in the code, not just that the tests pass.
