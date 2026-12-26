import pytest

from tests.database import is_server_database


@pytest.mark.parametrize(
    ("database_url", "expected"),
    [
        ("sqlite+aiosqlite:////home/me/.extralit/extralit.db?check_same_thread=False", True),
        ("sqlite+aiosqlite:////home/me/x/../.extralit/extralit.db", True),
        ("sqlite+aiosqlite:////home/me/.extralit/extralit-test.db", False),
        ("sqlite+aiosqlite:///:memory:", False),
        ("postgresql+asyncpg://postgres:postgres@localhost:5432/extralit", False),
    ],
)
def test_is_server_database(database_url: str, expected: bool):
    assert is_server_database(database_url, "/home/me/.extralit") is expected
