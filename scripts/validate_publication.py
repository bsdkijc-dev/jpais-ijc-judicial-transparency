"""Validate a publication record against JSON schema and privacy gate."""

import json
import sys
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.privacy.gate import PrivacyGate


def validate_publication_dict(payload: dict) -> list[str]:
    schema = json.loads((ROOT / "schemas" / "publication.schema.json").read_text(encoding="utf-8"))
    errors = []
    try:
        jsonschema.validate(instance=payload, schema=schema)
    except jsonschema.ValidationError as exc:
        errors.append(f"Schema error: {exc.message}")
    scan = PrivacyGate().scan_record(payload)
    if not scan.passed:
        errors.extend(scan.findings)
    return errors


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/validate_publication.py <publication.json>")
        sys.exit(1)
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    errs = validate_publication_dict(data)
    if errs:
        print("VALIDATION FAILED:", errs)
        sys.exit(1)
    print("VALIDATION PASSED")
