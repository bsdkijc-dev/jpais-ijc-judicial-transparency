"""Verify provenance and source hashes for all published records."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.catalogue.manager import list_public_catalogue
from src.database.connection import get_connection
from src.provenance.resolver import resolve_publication_provenance, verify_source_reference


if __name__ == "__main__":
    db_path = ROOT / "database" / "transparency.db"
    with get_connection(db_path) as conn:
        pubs = list_public_catalogue(conn)
        for p in pubs:
            prov = resolve_publication_provenance(conn, p["publication_id"])
            for row in prov:
                errs = verify_source_reference(row)
                if errs:
                    print(f"PROVENANCE ERROR [{p['publication_id']}]: {errs}")
                    sys.exit(1)
            print(f"PROVENANCE OK: {p['publication_id']} ({len(prov)} source(s))")
