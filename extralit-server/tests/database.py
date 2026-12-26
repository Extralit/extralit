import asyncio
from pathlib import Path

from sqlalchemy import make_url, orm
from sqlalchemy.ext.asyncio import async_scoped_session, async_sessionmaker

task: asyncio.Task | None = None


def set_task(t: asyncio.Task):
    global task
    task = t


def get_task() -> asyncio.Task:
    return task


TestSession = async_scoped_session(async_sessionmaker(expire_on_commit=False, future=True), get_task)
SyncTestSession = orm.scoped_session(orm.sessionmaker(class_=orm.Session, expire_on_commit=False))


def is_server_database(database_url: str, home_path: str) -> bool:
    """Whether the URL is the SQLite file the server uses when `EXTRALIT_DATABASE_URL` is unset."""
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        return False
    return Path(url.database).resolve() == Path(home_path, "extralit.db").resolve()
