"""Source hash and provenance lookup helpers."""

import hashlib
import re
import sqlite3
from typing import Any, Dict, List, Optional

from src.core.exceptions import ProvenanceError


HASH_HEX_RE = re.compile(r"^[a-f0-9]{64}$")


def compute_sha256_text(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def verify_sha256_hash(content: str, expected_hash: str) -> bool:
    if not HASH_HEX_RE.match(expected_hash or ""):
        return False
    return compute_sha256_text(content) == expected_hash


def validate_official_url(url: Optional[str], source_type: str) -> bool:
    if source_type == "SYNTHETIC":
        return True
    if not url:
        return source_type == "SECONDARY"
    lowered = url.strip().lower()
    if not (lowered.startswith("https://") or lowered.startswith("http://")):
        return False
    host = lowered.split("://", 1)[1].split("/", 1)[0]
    return "." in host and len(host) >= 4


def verify_source_reference(source_row: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if not source_row.get("source_title"):
        errors.append("Missing source_title")
    if not source_row.get("issuing_institution"):
        errors.append("Missing issuing_institution")
    if not source_row.get("document_identifier"):
        errors.append("Missing document_identifier")
    source_hash = source_row.get("source_hash", "")
    if not HASH_HEX_RE.match(source_hash):
        errors.append("Invalid SHA-256 source_hash format")
    source_type = source_row.get("source_type", "")
    if source_type not in {"OFFICIAL", "SECONDARY", "SYNTHETIC"}:
        errors.append(f"Invalid source_type: {source_type}")
    if not validate_official_url(source_row.get("official_url"), source_type):
        errors.append("Invalid official_url")
    if source_row.get("verification_status") == "BROKEN_LINK":
        errors.append("Source link marked as BROKEN_LINK")
    return errors


def resolve_publication_provenance(conn: sqlite3.Connection, publication_id: str) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT pr.provenance_id, pr.upstream_component, pr.extraction_method,
               pr.transformation_notes, pr.verified_flag,
               sr.source_id, sr.source_title, sr.issuing_institution,
               sr.source_type, sr.official_url, sr.document_identifier,
               sr.source_hash, sr.retrieval_date_utc, sr.verification_status
        FROM provenance_records pr
        JOIN public_source_references sr ON pr.source_id = sr.source_id
        WHERE pr.publication_id = ?
        """,
        (publication_id,),
    ).fetchall()
    if not rows:
        raise ProvenanceError(f"No provenance records found for publication {publication_id}")
    return [dict(r) for r in rows]
