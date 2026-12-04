import os

# One place for the Toolshop API address, so the tests can point at another
# environment without editing every file: set TOOLSHOP_API_URL to override it.
API = os.environ.get("TOOLSHOP_API_URL", "https://api.practicesoftwaretesting.com").rstrip("/")
