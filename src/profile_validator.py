from typing import Any

users: list[dict[str, Any]] = [
    {"id": 1, "username": "alice", "settings": {"notifications": True}},
    {"id": 2, "username": "bob"},
    {"id": 3, "username": "carol", "settings": {}},
    {"id": 4, "username": "dave", "settings": {"notifications": False}},
    {"id": 5, "username": "erin", "settings": None},
    {"id": 6, "username": "frank", "settings": {"notifications": None}},
]


def is_notified(user: dict[str, Any]) -> bool:
    """Return the user's notifications setting, defaulting to False.

    A missing key and an explicit None (common in API data) both count
    as "not set".
    """
    settings = user.get("settings") or {}
    notifications = settings.get("notifications")
    return notifications if notifications is not None else False


# Which scenario each sample user covers, so the output can be ticked off.
SCENARIOS = {
    "alice": "notifications on",
    "bob": "no settings at all",
    "carol": "settings without notifications",
    "dave": "notifications off",
    "erin": "settings is None",
    "frank": "notifications is None",
}


if __name__ == "__main__":
    for user in users:
        print(f"{user['username']} ({SCENARIOS[user['username']]}): {is_notified(user)}")