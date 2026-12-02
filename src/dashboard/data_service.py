"""Read-only data service for the local Transparency Dashboard (approved public records only)."""

import sqlite3
from typing import Any, Dict, List


PUBLIC_STATUSES = ("APPROVED_FOR_PUBLICATION", "PUBLISHED", "PERIODIC_REVIEW")


def get_overview_metrics(conn: sqlite3.Connection) -> Dict[str, int]:
    approved_pubs = conn.execute(
        "SELECT COUNT(*) FROM publications WHERE publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW') AND data_classification IN ('PUBLIC_APPROVED', 'PUBLIC_SYNTHETIC')"
    ).fetchone()[0]
    public_datasets = conn.execute(
        "SELECT COUNT(*) FROM public_dataset_registry d JOIN publications p ON d.publication_id = p.publication_id WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW')"
    ).fetchone()[0]
    source_records = conn.execute("SELECT COUNT(*) FROM public_source_references").fetchone()[0]
    methodology_docs = conn.execute(
        "SELECT COUNT(*) FROM methodology_documents WHERE publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED')"
    ).fetchone()[0]
    eval_reports = conn.execute(
        "SELECT COUNT(*) FROM evaluation_publications e JOIN publications p ON e.publication_id = p.publication_id WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW')"
    ).fetchone()[0]
    open_corrections = conn.execute(
        "SELECT COUNT(*) FROM correction_reports WHERE review_status NOT IN ('CLOSED', 'NOT_SUBSTANTIATED')"
    ).fetchone()[0]
    return {
        "approved_public_products": approved_pubs,
        "public_datasets": public_datasets,
        "source_records": source_records,
        "methodology_documents": methodology_docs,
        "published_evaluation_reports": eval_reports,
        "outstanding_correction_reports": open_corrections,
    }


def get_public_ai_disclosures(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT ai.*, p.title AS publication_title, p.publication_status, p.is_synthetic
        FROM ai_transparency_records ai
        JOIN publications p ON ai.publication_id = p.publication_id
        WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW')
        ORDER BY ai.created_at_utc DESC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def get_public_evaluation_scorecards(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT ev.*, p.title AS publication_title, p.publication_status
        FROM evaluation_publications ev
        JOIN publications p ON ev.publication_id = p.publication_id
        WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW')
        ORDER BY ev.evaluation_date_utc DESC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def get_data_dictionary_entries(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM data_dictionary ORDER BY domain_group, field_name").fetchall()
    return [dict(r) for r in rows]


def get_publication_history(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT pe.*, p.title, p.publication_status
        FROM publication_events pe
        JOIN publications p ON pe.publication_id = p.publication_id
        WHERE p.publication_status IN ('APPROVED_FOR_PUBLICATION', 'PUBLISHED', 'PERIODIC_REVIEW', 'SUPERSEDED', 'WITHDRAWN')
        ORDER BY pe.event_time_utc DESC
        """
    ).fetchall()
    return [dict(r) for r in rows]
