import pytest

from profile_validator import is_notified


@pytest.mark.parametrize("user, expected", [
    ({"id": 1, "username": "alice", "settings": {"notifications": True}}, True),
    ({"id": 2, "username": "bob"}, False),
    ({"id": 3, "username": "carol", "settings": {}}, False),
    ({"id": 4, "username": "dave", "settings": {"notifications": False}}, False),
], ids=["notifications_on", "missing_settings", "empty_settings", "notifications_off"])
def test_is_notified(user, expected):
    # "is", not "==": only a real True or False passes. With "==", a return value
    # of 0 would wrongly pass as False and 1 as True.
    assert is_notified(user) is expected
