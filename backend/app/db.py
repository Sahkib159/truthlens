import os
from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from app.models.report import StoredReport  # noqa: F401 - register table metadata

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./truthlens.db")
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
_engine_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **_engine_kwargs)


def init_db() -> None:
    """Create missing tables for the MVP. Use reviewed migrations before production."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    init_db()
    with Session(engine) as session:
        yield session
