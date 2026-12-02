"""Generate YAML public catalogue snapshot from approved database records."""

import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.catalogue.manager import list_public_catalogue
from src.database.connection import get_connection, utc_now_iso


if __name__ == "__main__":
    db_path = ROOT / "database" / "transparency.db"
    with get_connection(db_path) as conn:
        items = list_public_catalogue(conn)
    out = ROOT / "catalogue" / "generated_catalogue_snapshot.yaml"
    out.write_text(
        yaml.safe_dump({"generated_at_utc": utc_now_iso(), "publications": items}, sort_keys=False),
        encoding="utf-8",
    )
    print(f"Catalogue snapshot written to {out} ({len(items)} items)")
