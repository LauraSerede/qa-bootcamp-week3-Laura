"""Capstone, area A: the Toolshop cart API.

Source for every expected result: the Toolshop OpenAPI document,
https://api.practicesoftwaretesting.com/docs?api-docs.json (the cart endpoints).
See docs/capstone-design-notes.md for the design.

Every test makes its own cart. Most use the `cart` fixture, which deletes the cart
afterwards even if the test fails. The delete-cart test makes and deletes its own.
"""
import uuid

import pytest
import requests

API = "https://api.practicesoftwaretesting.com"
# Without this header the API answers validation errors with 404 instead of 422.
HEADERS = {"Accept": "application/json"}
TIMEOUT = 10


def add_item(cart_id, payload):
    return requests.post(f"{API}/carts/{cart_id}", json=payload, headers=HEADERS, timeout=TIMEOUT)


def get_cart(cart_id):
    return requests.get(f"{API}/carts/{cart_id}", headers=HEADERS, timeout=TIMEOUT)


def cart_lines(cart_id, product_id):
    """The cart's lines for one product. The spec doesn't document cart_items, so only
    the field names come from the response; the expected values come from my requests."""
    response = get_cart(cart_id)
    assert response.status_code == 200, f"GET cart: {response.status_code} {response.text}"
    return [item for item in response.json()["cart_items"] if item["product_id"] == product_id]


# A1. Spec: POST /carts/{id} takes product_id and quantity and answers 200
# "item added or updated". Catches: wrong product or quantity saved, or nothing saved.
def test_added_item_has_the_quantity_sent(cart, in_stock_product_id):
    response = add_item(cart, {"product_id": in_stock_product_id, "quantity": 3})

    assert response.status_code == 200, response.text
    assert response.json()["result"] == "item added or updated"
    lines = cart_lines(cart, in_stock_product_id)
    assert len(lines) == 1, f"Expected one line for the product, got {lines}"
    assert lines[0]["quantity"] == 3, f"Sent quantity 3, cart has {lines[0]['quantity']}"


# A2. Spec: the add-item body has required: [product_id, quantity] and quantity is an
# integer; 422 is a documented response. Catches: invalid input accepted and stored.
INVALID_PAYLOADS = {
    "missing_product_id": lambda product_id: {"quantity": 1},
    "missing_quantity": lambda product_id: {"product_id": product_id},
    "quantity_as_text": lambda product_id: {"product_id": product_id, "quantity": "two"},
    "quantity_as_decimal": lambda product_id: {"product_id": product_id, "quantity": 1.5},
}


@pytest.mark.parametrize(
    "make_payload", INVALID_PAYLOADS.values(), ids=INVALID_PAYLOADS.keys()
)
def test_invalid_add_item_payload_is_rejected(cart, in_stock_product_id, make_payload):
    response = add_item(cart, make_payload(in_stock_product_id))

    assert response.status_code == 422, f"Expected 422, got {response.status_code}: {response.text}"
    items = get_cart(cart).json()["cart_items"]
    assert items == [], f"A rejected request still changed the cart: {items}"


# A3. Spec: PUT /carts/{cartId}/product/quantity "Update quantity of item in cart".
# Catches: the update adds to the old quantity (2 + 5 = 7) or makes a second line.
def test_updating_the_quantity_replaces_it(cart, in_stock_product_id):
    add = add_item(cart, {"product_id": in_stock_product_id, "quantity": 2})
    assert add.status_code == 200, add.text

    update = requests.put(
        f"{API}/carts/{cart}/product/quantity",
        json={"product_id": in_stock_product_id, "quantity": 5},
        headers=HEADERS,
        timeout=TIMEOUT,
    )

    assert update.status_code == 200, update.text
    lines = cart_lines(cart, in_stock_product_id)
    assert [line["quantity"] for line in lines] == [5], f"Expected one line with quantity 5, got {lines}"


# A4. Spec: DELETE /carts/{cartId}/product/{productId} answers 204.
# Catches: the delete reports success but the item stays in the cart.
def test_removed_product_is_gone_from_the_cart(cart, in_stock_product_id):
    add = add_item(cart, {"product_id": in_stock_product_id, "quantity": 1})
    assert add.status_code == 200, add.text
    assert len(cart_lines(cart, in_stock_product_id)) == 1  # it really was there

    remove = requests.delete(
        f"{API}/carts/{cart}/product/{in_stock_product_id}", headers=HEADERS, timeout=TIMEOUT
    )

    assert remove.status_code == 204, remove.text
    assert cart_lines(cart, in_stock_product_id) == []


# A5. Spec: DELETE /carts/{cartId} answers 204, and GET /carts/{cartId} lists 404.
# Catches: deleted carts stay retrievable (which would also mean fixture cleanup fails).
def test_deleted_cart_cannot_be_retrieved():
    created = requests.post(f"{API}/carts", headers=HEADERS, timeout=TIMEOUT)
    assert created.status_code == 201, created.text
    cart_id = created.json()["id"]
    try:
        # Positive control: the same URL works before the delete, so a later 404
        # can't come from a wrong URL.
        before = get_cart(cart_id)
        assert before.status_code == 200 and before.json()["id"] == cart_id, before.text

        delete = requests.delete(f"{API}/carts/{cart_id}", headers=HEADERS, timeout=TIMEOUT)
        assert delete.status_code == 204, delete.text

        after = get_cart(cart_id)
        assert after.status_code == 404, f"Deleted cart still answers {after.status_code}: {after.text}"
    finally:
        # Cleanup if an assertion stopped the test before the delete. A 404 here is fine.
        requests.delete(f"{API}/carts/{cart_id}", headers=HEADERS, timeout=TIMEOUT)


# A6. Spec: GET /carts/{cartId} lists 404, ItemNotFoundResponse: "Returns when the
# resource is not found".
# Catches: a missing cart giving a 500 server error or an empty 200.
def test_unknown_cart_returns_404():
    never_created = uuid.uuid4().hex[:26]  # same length as real cart ids

    response = get_cart(never_created)

    assert response.status_code == 404, f"Expected 404, got {response.status_code}: {response.text}"
