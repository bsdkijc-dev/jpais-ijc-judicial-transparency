"""Public Information Catalogue manager."""

import sqlite3
from typing import Any, Dict, List, Optional


PUBLIC_VISIBLE_STATUSES = ("APPROVED_FOR_PUBLICATION", "PUBLISHED", "PERIODIC_REVIEW")


def list_public_catalogue(
    conn: sqlite3.Connection,
    category_id: Optional[str] = None,
    include_synthetic: bool = True,
) -> List[Dict[str, Any]]:
    query = """
        SELECT p.*, pc.name_id AS category_name_id, pc.name_en AS category_name_en
        FROM publications p
        JOIN publication_categories pc ON p.category_id = pc.category_id
        WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW')
          AND p.data_classification IN ('PUBLIC_APPROVED', 'PUBLIC_SYNTHETIC')
    """
    params: List[Any] = []
    if not include_synthetic:
        query += " AND p.is_synthetic = 0"
    if category_id:
        query += " AND p.category_id = ?"
        params.append(category_id)
    query += " ORDER BY p.updated_at_utc DESC"
    return [dict(r) for r in conn.execute(query, params).fetchall()]


def search_public_records(
    conn: sqlite3.Connection,
    court_name: Optional[str] = None,
    legal_domain: Optional[str] = None,
    case_type: Optional[str] = None,
    keyword: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query = """
        SELECT r.*, p.publication_status, p.current_version, sr.official_url, sr.source_hash, sr.source_type
        FROM public_information_records r
        JOIN publications p ON r.publication_id = p.publication_id
        JOIN public_source_references sr ON r.source_id = sr.source_id
        WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW')
          AND r.data_classification IN ('PUBLIC_APPROVED', 'PUBLIC_SYNTHETIC')
    """
    params: List[Any] = []
    if court_name:
        query += " AND LOWER(r.court_name) LIKE LOWER(?)"
        params.append(f"%{court_name}%")
    if legal_domain:
        query += " AND LOWER(r.legal_domain) LIKE LOWER(?)"
        params.append(f"%{legal_domain}%")
    if case_type:
        query += " AND LOWER(r.case_type) LIKE LOWER(?)"
        params.append(f"%{case_type}%")
    if keyword:
        query += " AND (LOWER(r.summary_text) LIKE LOWER(?) OR LOWER(r.legal_issue) LIKE LOWER(?))"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    query += " ORDER BY r.judgment_date DESC"
    return [dict(r) for r in conn.execute(query, params).fetchall()]
