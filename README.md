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

## Run the tests

```bash
pytest
```

You should see `1 passed`. Because `pytest.ini` puts `src` on the path, your tests can import the code directly:

```python
from chatbot import ask, all_answers
from agent import run_agent
```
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

Expected result: `4 failed, 20 passed`. The 4 failures are in `test_shop_data.py` and are on purpose (see below). To run one file, give its path, for example `pytest tests/test_api.py -v`.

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

All four tests in `test_shop_data.py` fail because `shop.db` contains data that breaks the rules. The tests are doing their job by exposing it:

- `test_every_order_has_a_customer`: 3 orders point to customers that don't exist.
- `test_no_two_customers_share_an_email`: 2 email addresses are each used by 2 customers.
- `test_every_order_item_has_a_quantity_of_at_least_1`: 4 order items have a quantity of 0 or less.
- `test_every_order_has_at_least_one_item`: 2 orders have no items.

Each failure message lists the rows that broke the rule.

### Other files

- `python_basics/requests_basics.py`: sends a GET to `/products` and prints the status code and the `total`.
- `src/main.py`: the functions the pytest code-along tests (`get_weather`, `add`, `divide`, `is_prime`).
