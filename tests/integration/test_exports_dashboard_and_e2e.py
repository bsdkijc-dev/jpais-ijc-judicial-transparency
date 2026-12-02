"""Integration tests for exports, dashboard access controls, audit logs, and E2E workflow."""

import csv
import json
import sqlite3
from pathlib import Path
import pytest

from src.approval.workflow import record_human_approval
from src.catalogue.manager import list_public_catalogue, search_public_records
from src.core.exceptions import ExportValidationError
from src.dashboard.data_service import get_overview_metrics, get_public_evaluation_scorecards
from src.database.connection import transaction, utc_now_iso
from src.exports.engine import export_publication
from src.privacy.gate import PrivacyGate
from src.provenance.resolver import compute_sha256_text
from src.publication.lifecycle import register_publication, transition_publication_status


def test_34_export_csv_json_jsonld_md_ttl_pdf(db_conn: sqlite3.Connection, tmp_path: Path):
    for fmt in ["CSV", "JSON", "JSON-LD", "MARKDOWN", "RDF_TURTLE", "PDF"]:
        out = export_publication(db_conn, "PUB-SYN-001", fmt, tmp_path)
        assert out.exists() and out.stat().st_size > 0


def test_35_csv_integrity_and_source_attribution(db_conn: sqlite3.Connection, tmp_path: Path):
    out = export_publication(db_conn, "PUB-SYN-001", "CSV", tmp_path)
    with out.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["source_id"] == "SRC-SYN-001"
    assert len(rows[0]["source_hash"]) == 64
    assert rows[0]["licence_status"] == "UNSPECIFIED_PENDING_VERIFICATION"


def test_36_json_and_jsonld_validity(db_conn: sqlite3.Connection, tmp_path: Path):
    j_path = export_publication(db_conn, "PUB-SYN-001", "JSON", tmp_path)
    j_data = json.loads(j_path.read_text(encoding="utf-8"))
    assert j_data["metadata"]["publication_id"] == "PUB-SYN-001"
    assert j_data["metadata"]["is_synthetic"] is True

    ld_path = export_publication(db_conn, "PUB-SYN-001", "JSON-LD", tmp_path)
    ld_data = json.loads(ld_path.read_text(encoding="utf-8"))
    assert ld_data["@context"] == "https://schema.org/"
    assert ld_data["@type"] == "Dataset"


def test_37_invalid_licence_declaration_blocked(db_conn: sqlite3.Connection, tmp_path: Path):
    with pytest.raises(ExportValidationError):
        export_publication(db_conn, "PUB-SYN-001", "JSON", tmp_path, licence_status="")


def test_38_export_blocked_for_draft_publication(db_conn: sqlite3.Connection, tmp_path: Path):
    register_publication(
        db_conn, "PUB-DRAFT-EXP", "Draft Export Block", "Should not export.", "judgment_metadata",
        "02-judgment-metadata", "PUBLIC_APPROVED", "HUMAN_VERIFIED", "methodology/metadata_methodology.md", ["JSON"]
    )
    with pytest.raises(ExportValidationError):
        export_publication(db_conn, "PUB-DRAFT-EXP", "JSON", tmp_path)


def test_39_export_reproducibility(db_conn: sqlite3.Connection, tmp_path: Path):
    p1 = export_publication(db_conn, "PUB-SYN-001", "CSV", tmp_path / "run1")
    p2 = export_publication(db_conn, "PUB-SYN-001", "CSV", tmp_path / "run2")
    assert p1.read_text(encoding="utf-8") == p2.read_text(encoding="utf-8")


def test_40_dashboard_hides_unpublished_records(db_conn: sqlite3.Connection):
    register_publication(
        db_conn, "PUB-HIDDEN-1", "Hidden Draft", "Must stay hidden.", "judgment_metadata",
        "02-judgment-metadata", "PUBLIC_APPROVED", "HUMAN_VERIFIED", "methodology/metadata_methodology.md", ["JSON"]
    )
    catalogue_ids = {c["publication_id"] for c in list_public_catalogue(db_conn)}
    assert "PUB-SYN-001" in catalogue_ids
    assert "PUB-HIDDEN-1" not in catalogue_ids


def test_41_search_public_records_filters(db_conn: sqlite3.Connection):
    hits = search_public_records(db_conn, legal_domain="Perdata")
    assert len(hits) == 1
    assert hits[0]["record_id"] == "REC-SYN-001"
    assert search_public_records(db_conn, legal_domain="Pidana") == []


def test_42_evaluation_report_provenance_and_limitations(db_conn: sqlite3.Connection):
    scorecards = get_public_evaluation_scorecards(db_conn)
    assert len(scorecards) == 1
    assert scorecards[0]["benchmark_type"] == "SYNTHETIC"
    assert "does not prove real-world" in scorecards[0]["limitations"]


def test_43_audit_logging_populated(db_conn: sqlite3.Connection):
    count = db_conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]
    assert count >= 2


def test_44_all_21_sqlite_tables_exist(db_conn: sqlite3.Connection):
    tables = {
        r[0] for r in db_conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    }
    expected = {
        "publications", "publication_versions", "publication_categories",
        "public_information_records", "public_source_references",
        "public_dataset_registry", "public_dataset_versions",
        "data_dictionary", "methodology_documents", "ai_transparency_records",
        "evaluation_publications", "provenance_records", "publication_reviews",
        "privacy_assessments", "human_approvals", "publication_events",
        "correction_reports", "correction_actions", "withdrawal_records",
        "public_export_records", "audit_logs",
    }
    assert expected.issubset(tables)


def test_45_overview_metrics_accurate(db_conn: sqlite3.Connection):
    m = get_overview_metrics(db_conn)
    assert m["approved_public_products"] == 1
    assert m["methodology_documents"] == 7


def test_46_end_to_end_publication_workflow(db_conn: sqlite3.Connection, tmp_path: Path):
    now = utc_now_iso()
    src_hash = compute_sha256_text("E2E_OFFICIAL_JUDGMENT_FIXTURE")
    with transaction(db_conn):
        db_conn.execute(
            "INSERT INTO public_source_references (source_id, source_title, issuing_institution, source_type, official_url, document_identifier, source_hash, retrieval_date_utc, verification_status) VALUES ('SRC-E2E-1', 'Putusan E2E', 'Mahkamah Agung RI', 'OFFICIAL', 'https://putusan3.mahkamahagung.go.id/direktori/putusan/e2e.html', '100/Pdt/2026', ?, ?, 'SOURCE_VERIFIED')",
            (src_hash, now),
        )
    register_publication(
        db_conn, "PUB-E2E-1", "E2E Verified Metadata", "End-to-end verified publication.", "judgment_metadata",
        "02-judgment-metadata", "PUBLIC_APPROVED", "HUMAN_VERIFIED", "methodology/metadata_methodology.md", ["JSON", "CSV"]
    )
    scan = PrivacyGate().scan_record({"title": "E2E Verified Metadata", "summary": "Clean public summary."})
    assert scan.passed is True
    with transaction(db_conn):
        db_conn.execute(
            "INSERT INTO provenance_records (provenance_id, publication_id, source_id, upstream_component, extraction_method, transformation_notes, verified_flag) VALUES ('PROV-E2E-1', 'PUB-E2E-1', 'SRC-E2E-1', '02-judgment-metadata', 'RULE_BASED', 'E2E test', 1)"
        )
        db_conn.execute(
            "INSERT INTO privacy_assessments (assessment_id, publication_id, automated_scan_passed, human_review_passed, findings_json, assessor_role_id) VALUES ('PRIV-E2E-1', 'PUB-E2E-1', 1, 1, '[]', 'privacy_role')"
        )
    record_human_approval(db_conn, "PUB-E2E-1", "governance_lead", "APPROVED", "0.1.0", True, "Approved E2E")
    for st in ["SOURCE_VALIDATION", "DATA_QUALITY_REVIEW", "PRIVACY_REVIEW", "LEGAL_AND_CONTEXT_REVIEW", "HUMAN_APPROVAL", "APPROVED_FOR_PUBLICATION", "PUBLISHED"]:
        transition_publication_status(db_conn, "PUB-E2E-1", st, "governance_lead")

    out = export_publication(db_conn, "PUB-E2E-1", "JSON", tmp_path, licence_status="CC-BY-4.0")
    assert out.exists()
