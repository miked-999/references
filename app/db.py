"""Database engine and session utilities (SQLite) with multi-DB support.

Provides:
- `get_engine_for(db)` – engine for a named DB (e.g., 'sample_data', 'smr_data').
- `init_db(db=None)` – create all tables for the selected DB (defaults to main data.db).
- `get_session(db=None)` – FastAPI dependency yielding a session for the selected DB.

DB name mapping (SQLite files under project root):
- None (default): `data.db`
- 'sample_data' → `data/sample_data.db`
- 'smr_data' → `data/smr_data.db`
"""

from pathlib import Path
from sqlmodel import SQLModel, create_engine, Session
from typing import Optional, Dict
from fastapi import Query

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data.db"

_ENGINE_CACHE: Dict[Path, any] = {}


def _resolve_db_path(db: Optional[str]) -> Path:
    if not db:
        return DEFAULT_DB_PATH
    if db == "sample_data":
        return BASE_DIR / "data" / "sample_data.db"
    if db == "smr_data":
        return BASE_DIR / "data" / "smr_data.db"
    # Fallback: treat as filename under data/
    return BASE_DIR / "data" / f"{db}.db"


def get_engine_for(db: Optional[str] = None):
    """Return a SQLAlchemy engine for the given DB name, cached per path."""
    path = _resolve_db_path(db)
    if path not in _ENGINE_CACHE:
        url = f"sqlite:///{path}"
        eng = create_engine(url, connect_args={"check_same_thread": False})
        _ENGINE_CACHE[path] = eng
    return _ENGINE_CACHE[path]


def init_db(db: Optional[str] = None) -> None:
    """Create tables if they don't exist for the selected DB (idempotent)."""
    eng = get_engine_for(db)
    SQLModel.metadata.create_all(eng)


def get_session(db: Optional[str] = Query(default=None)) -> Session:
    """FastAPI dependency yielding a session for the selected DB.

    The DB can be provided via query param `db`, e.g., `?db=sample_data`.
    """
    # Ensure tables exist for the selected DB on first use
    init_db(db=db)
    eng = get_engine_for(db)
    with Session(eng) as session:
        yield session
