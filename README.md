# QA Bootcamp: Week 3 starter

This is your starting point for Week 3. Create your own copy with **Use this template**, then clone your copy.

## What's in here

| Folder | What it's for |
|---|---|
| `data/` | `shop.db`, a SQLite database for an online hardware shop (customers, products, orders, order_items). |
| `sql/` | Your SQL queries go here. |
| `python_basics/` | Your Python practice scripts go here. |
| `src/` | Code you will test: `chatbot/` (a returns-policy chatbot) and `agent/` (a customer-support agent). Treat both as black boxes: test them through their functions and don't read their code. |
| `tests/` | Your pytest tests. `test_setup.py` checks your environment is ready. |

## You need

Python 3.9 or newer. Check with `python3 --version` (on Windows: `python --version`).

## Set up

Create a virtual environment in the project folder:

```bash
python3 -m venv venv
```

Activate it.

Mac or Linux:

```bash
source venv/bin/activate
```

Windows:

```
venv\Scripts\activate
```

Install the packages:

```bash
pip install -r requirements.txt
```

## Running the tests

Activate the venv first, then run:

```bash
pytest -rx
```

Expected result: **`71 passed, 14 xfailed`**, and no failures. `-rx` lists every expected failure with its reason. Use `pytest -v -rx` to see each test by name. To run one file, give its path, for example `pytest tests/test_capstone_api.py -v`.

- `pytest` runs everything in `tests/` (`pytest.ini` sets `testpaths = tests`). Experiments live in `experiments/` and only run with `pytest experiments/`.
- The API tests call the live demo API at `https://api.practicesoftwaretesting.com`, so they need an internet connection. The address lives in one place, `tests/api_settings.py`. To point the tests at another environment, set the `TOOLSHOP_API_URL` environment variable.
- CI runs the same suite on every push and pull request ([.github/workflows/tests.yml](.github/workflows/tests.yml)).
- `pytest.ini` puts `src` on the path, so tests import the code directly (`from chatbot import ask`, `from agent import run_agent`).

### What each test file covers

| File | What it covers |
|---|---|
| `tests/test_setup.py` | Checks the environment is ready. |
| `tests/test_pytest_basics.py` | Code-along from the pytest tutorial: assertions, `pytest.raises` and a parametrized test, on the small functions in `src/main.py`. |
| `tests/test_profile_validator.py` | `is_notified` with four parametrized cases: notifications on, no settings, empty settings, notifications off. |
| `tests/test_api.py` | `GET /products` returns 200 with a `total` above 0, and the first product has a name and a price. |
| `tests/test_cart.py` | Adding a product to a cart works, and a missing quantity is rejected with 422. |
| `tests/test_shop_data.py` | Data-quality rules 1, 2, 3 and 5 on `data/shop.db` (read-only). |
| `tests/test_agent.py` | The mock support agent (`run_agent`), checked against its five rules over five requests: right tools, exact arguments, final order statuses, and no extra steps. |
| `tests/test_capstone_api.py` | Capstone Area A. The cart API against its OpenAPI spec: the quantity is stored, invalid payloads get 422 (parametrized), an update replaces the quantity, a removed product is gone, a deleted cart returns 404, an unknown cart returns 404. Each test makes its own cart and deletes it. |
| `tests/test_capstone_db.py` | Capstone Area B. My rules 4 and 6–12 on `shop.db` (read-only, parametrized), plus a self-check that the SQL for all 12 rules accepts clean data and finds a planted bad row, on an in-memory database. |
| `tests/conftest.py` | Shared fixtures. `cart` creates a cart and deletes it afterwards, even if the test fails. `db` opens `shop.db` read-only. `product_id` and `in_stock_product_id` look up real products. |

### Tests that are expected to fail, and why

These 14 tests are correct, but they fail because the thing they test has a known defect. Each one is marked `@pytest.mark.xfail(strict=True, reason=...)`. The reason says what's wrong and how I found it, and `pytest -rx` prints it.

| Test | Known defect |
|---|---|
| `test_shop_data::test_every_order_has_a_customer` | Orders 1, 24 and 48 point to customers 9003, 9002 and 9001, which don't exist |
| `test_shop_data::test_no_two_customers_share_an_email` | Two emails are each shared by two customers (10 and 29, 6 and 22) |
| `test_shop_data::test_every_order_item_has_a_quantity_of_at_least_1` | Order items 77 and 135 have quantity 0, and items 110 and 130 have -2 and -1 |
| `test_shop_data::test_every_order_has_at_least_one_item` | Orders 11 and 36 have no items |
| `test_capstone_db::test_shop_db_follows_rule[R9_total_matches_items]` | Order 57's total is 477.90, but its items add up to 467.90 |
| `test_agent::test_right_tools_called[cancel_2002_delivered]` | Asked to cancel delivered order 2002, the agent refunds it instead |
| `test_agent::test_right_tools_called[status_1003]` | A status lookup of order 1003 cancels it |
| `test_agent::test_arguments_exactly_right[refund_2001_broken]` | The refund amount is sent as the text `'80'`, not the number 80.0 |
| `test_agent::test_arguments_exactly_right[cancel_2002_delivered]` | An unrequested refund of 55.0 on order 2002 |
| `test_agent::test_every_order_has_the_right_status[cancel_2002_delivered]` | Order 2002 ends up `refunded`, but the reply says it was cancelled |
| `test_agent::test_every_order_has_the_right_status[status_1003]` | Order 1003 ends up `cancelled`, but the reply says it's pending |
| `test_agent::test_no_more_steps_than_needed[cancel_1002]` | 6 tool calls to cancel order 1002, where 2 are needed |
| `test_agent::test_no_more_steps_than_needed[cancel_2002_delivered]` | An extra step: the unrequested refund |
| `test_agent::test_no_more_steps_than_needed[status_1003]` | An extra step: the unrequested cancel |

**Why `strict=True`:** if a test marked with `strict=True` starts passing, pytest reports it as a failure (XPASS(strict)) and doesn't let it pass quietly. That's useful for a known defect, because it tells me straight away that the bug may have been fixed and I need to check it and remove the mark, so the mark can't stay on a test after the bug is gone.

### Open question for the API owner

Without the `Accept: application/json` header, a request with a missing quantity gets `404 "Resource not found"`. With the header, it gets `422 "The quantity field is required."`. Should a missing quantity return 422 whatever the `Accept` header is? A 404 tells the caller the cart doesn't exist, which isn't true. My tests send the header, so they don't depend on the answer, but other clients might.

## Day 12 additions

- `sql/data-quality.sql`: five queries, one for each data-quality rule on `shop.db`, plus a stretch query that checks order totals. Each query returns the rows that break its rule, so no rows means the rule holds.
- `python_basics/`: practice files from the Python video, one per topic (dictionaries, functions, conditionals). Run one with `python python_basics/dictionaries.py`.
- `src/profile_validator.py`: a Python port of my TypeScript profile validator. `is_notified(user)` returns the `notifications` value, and `False` when `settings` or `notifications` is missing or `None`. Run it with `python src/profile_validator.py`.
## Day 13 additions

### How to run the tests

Activate the venv first, then run:

```bash
pytest -v
```

_Out of date: see [Running the tests](#running-the-tests) for the current result._ To run one file, give its path, for example `pytest tests/test_api.py -v`.

`test_api.py` and `test_cart.py` call the live API at `https://api.practicesoftwaretesting.com`, so they need an internet connection.

### What each test file covers

| File | What it covers |
|---|---|
| `tests/test_pytest_basics.py` | Code-along from the Tech With Tim pytest tutorial: a first test, assertions with messages, `pytest.raises`, and a parametrized test. It tests the small functions in `src/main.py`. |
| `tests/test_profile_validator.py` | One parametrized test for `is_notified`, with four cases: notifications on, no settings, empty settings, and notifications off. |
| `tests/test_api.py` | `GET /products` returns 200 with a `total` greater than 0, and the first product has a name and a price. |
| `tests/test_cart.py` | Adding a product to a cart works, and a missing quantity is rejected with 422. It uses the `cart` fixture. |
| `tests/test_shop_data.py` | Data-quality rules 1, 2, 3 and 5 from `sql/data-quality.sql`, run against `data/shop.db`. Each test passes only if its query returns no rows. |
| `tests/conftest.py` | Shared fixtures. `cart` creates a cart and deletes it afterwards, even if the test fails. `product_id` gets a real product id. `db` opens `shop.db` read-only and closes it afterwards. |

### Tests that fail on purpose

_These are now marked as expected failures: see [Tests that are expected to fail, and why](#tests-that-are-expected-to-fail-and-why)._

All four tests in `test_shop_data.py` fail because `shop.db` contains data that breaks the rules. The tests are doing their job by exposing it:

- `test_every_order_has_a_customer`: 3 orders point to customers that don't exist.
- `test_no_two_customers_share_an_email`: 2 email addresses are each used by 2 customers.
- `test_every_order_item_has_a_quantity_of_at_least_1`: 4 order items have a quantity of 0 or less.
- `test_every_order_has_at_least_one_item`: 2 orders have no items.

Each failure message lists the rows that broke the rule.

### Other files

- `python_basics/requests_basics.py`: sends a GET to `/products` and prints the status code and the `total`.
- `src/main.py`: the functions the pytest code-along tests (`get_weather`, `add`, `divide`, `is_prime`).

## Day 14 additions

### Regression tests and experiments

- `pytest` runs the **regression tests** in `tests/` (`pytest.ini` sets `testpaths = tests`).
- `pytest experiments/` runs **today's experiments** in `experiments/`. They are kept separate so the regular test suite never includes them.

### New files

| File | What it covers |
|---|---|
| `tests/test_agent.py` | Regression tests for the mock support agent (`run_agent`). One test function per check, each parametrized over five requests: the right tools were called and no forbidden tool, the arguments are exactly right, every order ends with the right status, and the agent took no more steps than needed. The expected values come from the agent's rules, not from its output. |
| `experiments/test_chatbot_rules.py` | Chatbot experiments: `rule_check(question, answer)`, my labels for all 20 answers, a parametrized test that checks `rule_check` agrees with my labels, and a pass-at-k test that asks question 1 ten times and needs at least 8 good answers. |
| `experiments/compare_metrics.py` | Compares the rules and a `difflib` similarity score against my labels and prints a four-outcome table for each. Run it with `python experiments/compare_metrics.py`. |

### Tests that fail on purpose

_The 9 agent failures are now marked as expected failures: see [Tests that are expected to fail, and why](#tests-that-are-expected-to-fail-and-why)._

- `pytest`: 9 tests in `tests/test_agent.py` fail because the agent has real defects. It refunds a delivered order it was asked to cancel, cancels an order it was only asked to look up, sends the refund amount as text (`'80'`), and takes extra steps. They fail alongside the 4 data-quality tests from Day 13.
- `pytest experiments/`: 3 cases fail (q3b, q4d, q5d). These are where my rules disagree with my own labels. The pass-at-k test passes or fails at random, because the chatbot gives a good answer to question 1 only about 70% of the time.

## Day 15: Week 3 capstone

Areas tested: **A. Toolshop API** and **B. Shop database**.

| Document | What's in it |
|---|---|
| [docs/capstone-design-notes.md](docs/capstone-design-notes.md) | Area choices with reasons, and the test design notes (written before the tests) |
| [docs/capstone-report.md](docs/capstone-report.md) | Results, failure table, diagnosis of order 57, limitations, CI link and AI log |
| [docs/test-run-output.txt](docs/test-run-output.txt) | Full `pytest -v -rxX` output |

How to run the suite, the expected result and the expected-failure list are in [Running the tests](#running-the-tests) at the top.

### New files

| File | What it covers |
|---|---|
| `tests/test_capstone_api.py` | Cart API against its OpenAPI spec: the quantity is stored, invalid payloads get 422 (parametrized), an update replaces the quantity, removing a product works, a deleted cart returns 404, an unknown cart returns 404. Each test makes its own cart and deletes it. |
| `tests/test_capstone_db.py` | Rules 4 and 6–12 on `shop.db`, opened read-only (parametrized), plus a self-check, on an in-memory database, that the SQL for all 12 rules accepts clean data and finds a planted violation. The Day 13 queries are imported from `test_shop_data.py`, so the self-check tests the exact SQL that runs. |
| `tests/conftest.py` | New `in_stock_product_id` fixture: an in-stock, non-rental product looked up at run time. |

## Feedback changes (week3-feedback)

Changes from this week's feedback that apply to this repo:

| Feedback | Change |
|---|---|
| Wednesday: `== False` / `== True` can pass wrongly, for example if the function returned `0` | `tests/test_profile_validator.py` now asserts with `is`, so only a real `True` or `False` passes |
| Tuesday: the validator output prints names but not which scenario each user covers | `src/profile_validator.py` prints a label per user, for example `carol (settings without notifications): False` |
| Tuesday: the bug report says "High" with no number behind it | `sql/data-quality.sql` has a Rule 1 impact query: 57 of 60 orders survive a join to customers, so 3 vanish from joined reports |
| Monday: use an environment setting for the API URL | The address lives in `tests/api_settings.py`, and can be overridden with `TOOLSHOP_API_URL` |
| Wednesday: raise the missing-header behaviour with the API owner | Added as an open question in the README |
