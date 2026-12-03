import requests

BASE_URL = "https://api.practicesoftwaretesting.com"


def test_get_products_returns_200_and_a_total():
    response = requests.get(f"{BASE_URL}/products", timeout=10)

    assert response.status_code == 200
    total = response.json()["total"]
    assert isinstance(total, int), f"total should be a number, got {total!r}"
    assert total > 0, f"total should be greater than 0, got {total}"


def test_first_product_has_a_name_and_a_price():
    response = requests.get(f"{BASE_URL}/products", timeout=10)

    assert response.status_code == 200
    first_product = response.json()["data"][0]
    assert isinstance(first_product["name"], str) and first_product["name"] != ""
    assert isinstance(first_product["price"], (int, float))
    assert first_product["price"] > 0
