"""Generate a public export bundle for an approved publication."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.database.connection import get_connection
from src.exports.engine import export_publication


if __name__ == "__main__":
    pub_id = sys.argv[1] if len(sys.argv) > 1 else "PUB-SYN-001"
    fmt = sys.argv[2] if len(sys.argv) > 2 else "JSON"
    db_path = ROOT / "database" / "transparency.db"
    with get_connection(db_path) as conn:
        path = export_publication(conn, pub_id, fmt, ROOT / "exports_out")
    print(f"Generated export: {path}")
