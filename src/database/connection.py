"""Transaction-safe SQLite connection, initialization, and audit logging."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

from src.core.config import PACKAGE_ROOT


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_connection(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def initialise_database(db_path: Path | str, schema_path: Optional[Path] = None) -> None:
    schema_file = schema_path or (PACKAGE_ROOT / "database" / "schema.sql")
    sql = schema_file.read_text(encoding="utf-8")
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with get_connection(db_path) as conn:
        conn.executescript(sql)
        conn.commit()


def write_audit_log(
    conn: sqlite3.Connection,
    event_type: str,
    entity_type: str,
    entity_id: str,
    actor_role_id: str,
    details: Dict[str, Any],
) -> None:
    conn.execute(
        """
        INSERT INTO audit_logs (event_type, entity_type, entity_id, actor_role_id, details_json, created_at_utc)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (event_type, entity_type, entity_id, actor_role_id, json.dumps(details, sort_keys=True), utc_now_iso()),
    )
