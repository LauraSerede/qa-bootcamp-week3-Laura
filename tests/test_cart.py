import requests

API = "https://api.practicesoftwaretesting.com"
# Without this header the API answers validation errors with 404 instead of 422.
HEADERS = {"Accept": "application/json"}


def test_adding_a_product_works(cart, product_id):
    print(f"cart id: {cart}")

    add = requests.post(
        f"{API}/carts/{cart}",
        json={"product_id": product_id, "quantity": 1},
        headers=HEADERS,
        timeout=10,
    )
    assert add.status_code == 200
    assert add.json()["result"] == "item added or updated"

    get = requests.get(f"{API}/carts/{cart}", headers=HEADERS, timeout=10)
    assert get.status_code == 200
    product_ids_in_cart = [item["product_id"] for item in get.json()["cart_items"]]
    assert product_id in product_ids_in_cart


def test_missing_quantity_is_rejected(cart, product_id):
    print(f"cart id: {cart}")

    response = requests.post(
        f"{API}/carts/{cart}",
        json={"product_id": product_id},
        headers=HEADERS,
        timeout=10,
    )
    assert response.status_code == 422
    assert "quantity" in response.json()["message"]
