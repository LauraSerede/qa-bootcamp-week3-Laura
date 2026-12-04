import sqlite3
from pathlib import Path

import pytest
import requests

API = "https://api.practicesoftwaretesting.com"
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "shop.db"


@pytest.fixture
def db():
    # Setup: open shop.db read-only, so the tests can't change the data.
    connection = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

    yield connection

    # Cleanup: close the connection, even if the test failed.
    connection.close()


@pytest.fixture
def cart():
    # Setup: create a new cart before the test.
    response = requests.post(f"{API}/carts", timeout=10)
    assert response.status_code == 201, f"Could not create a cart: {response.status_code} {response.text}"
    cart_id = response.json()["id"]

    yield cart_id

    # Cleanup: delete the cart after the test, even if the test failed.
    requests.delete(f"{API}/carts/{cart_id}", timeout=10)


@pytest.fixture
def in_stock_product_id():
    # Read only. Picks a product that can be bought (in stock, not a rental),
    # so a refused add can't be blamed on the product. No id is hard-coded,
    # because the demo data can be reset.
    response = requests.get(
        f"{API}/products",
        params={"is_rental": "false"},
        headers={"Accept": "application/json"},
        timeout=10,
    )
    assert response.status_code == 200, f"Could not list products: {response.status_code}"
    for product in response.json()["data"]:
        if product["in_stock"] and not product["is_rental"]:
            return product["id"]
    pytest.fail("No in-stock, non-rental product on the first page of GET /products")


@pytest.fixture
def product_id():
    # Read only, so there is nothing to clean up.
    response = requests.get(f"{API}/products", timeout=10)
    assert response.status_code == 200
    return response.json()["data"][0]["id"]
