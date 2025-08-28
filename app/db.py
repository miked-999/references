"""Database engine and session utilities (SQLite).

Provides:
- `engine` – SQLAlchemy engine bound to SQLite file `data.db`
- `init_db()` – create all tables if missing
- `get_session()` – FastAPI dependency yielding a SQLModel Session
"""

from pathlib import Path
from sqlmodel import SQLModel, create_engine, Session

DB_PATH = Path(__file__).resolve().parent.parent / "data.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)


def init_db() -> None:
    """Create tables if they don't exist (safe to call repeatedly)."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Session:
    """FastAPI dependency yielding a short-lived DB session."""
    with Session(engine) as session:
        yield session
