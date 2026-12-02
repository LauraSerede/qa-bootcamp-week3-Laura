import requests

response = requests.get("https://api.practicesoftwaretesting.com/products", timeout=10)

print("Status code:", response.status_code)

data = response.json()
print("Total:", data["total"])
