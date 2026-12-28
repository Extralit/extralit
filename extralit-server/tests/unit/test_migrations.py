import sqlite3
from contextlib import closing
from uuid import NAMESPACE_OID, uuid5

import pytest

from extralit_server.cli.database.migrate import migrate_db
from extralit_server.settings import settings

NOW = "2024-01-01 00:00:00.000000"
DATASET_CHILDREN = ("fields", "questions", "records", "responses")


def _id(name: str) -> str:
    return uuid5(NAMESPACE_OID, name).hex


def _insert(db: sqlite3.Connection, table: str, **values) -> None:
    values = {"id": _id(table), "inserted_at": NOW, "updated_at": NOW, **values}
    db.execute(
        f"INSERT INTO {table} ({', '.join(f'[{column}]' for column in values)}) VALUES ({', '.join('?' * len(values))})",
        [*values.values()],
    )


def _child_counts(db: sqlite3.Connection) -> dict[str, int]:
    return {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in DATASET_CHILDREN}


def test_sqlite_migrations_keep_child_rows(tmp_path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "extralit.db"
    monkeypatch.setattr(settings, "database_url", f"sqlite+aiosqlite:///{path}")
    kept = dict.fromkeys(DATASET_CHILDREN, 1)

    migrate_db("b8458008b60e")
    with closing(sqlite3.connect(path)) as db, db:
        _insert(db, "workspaces", name="w")
        _insert(db, "users", first_name="u", username="u", role="owner", api_key="k", password_hash="p")
        _insert(db, "datasets", name="d", status="ready", workspace_id=_id("workspaces"), allow_extra_metadata=True)
        _insert(db, "fields", name="f", title="f", required=True, settings="{}", dataset_id=_id("datasets"))
        _insert(db, "questions", name="q", title="q", required=True, settings="{}", dataset_id=_id("datasets"))
        _insert(db, "records", fields="{}", dataset_id=_id("datasets"))
        _insert(db, "responses", values="{}", status="submitted", record_id=_id("records"), user_id=_id("users"))

    migrate_db("13da2d87e660")
    with closing(sqlite3.connect(path)) as db, db:
        assert _child_counts(db) == kept
        version = {"dataset_id": _id("datasets"), "object_key": "k", "etag": "e", "checksum": "c"}
        _insert(db, "schema_versions", id=_id("v1"), version=1, **version)
        _insert(db, "schema_versions", id=_id("v2"), version=2, parent_version_id=_id("v1"), **version)
        db.execute("UPDATE datasets SET current_schema_version_id = ?", [_id("v2")])

    migrate_db("head")
    with closing(sqlite3.connect(path)) as db:
        assert _child_counts(db) == kept
        assert db.execute("SELECT current_schema_version_id FROM datasets").fetchone() == (_id("v2"),)
        assert db.execute("SELECT parent_version_id FROM schema_versions WHERE version = 2").fetchone() == (_id("v1"),)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []

    migrate_db("b8458008b60e")
    with closing(sqlite3.connect(path)) as db:
        assert _child_counts(db) == kept
