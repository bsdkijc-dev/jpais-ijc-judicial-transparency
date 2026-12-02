"""Publication gate, approval, version history, correction, and withdrawal tests."""

import sqlite3
import pytest

from src.approval.workflow import record_human_approval
from src.core.exceptions import (
    CorrectionWorkflowError,
    DuplicatePublicationError,
    PublicationGateError,
)
from src.correction.manager import submit_correction_report, transition_correction_status
from src.database.connection import transaction, utc_now_iso
from src.provenance.resolver import compute_sha256_text
from src.publication.lifecycle import (
    register_publication,
    transition_publication_status,
    withdraw_publication,
)


def _create_draft(conn: sqlite3.Connection, pub_id: str, title: str, classification: str = "PUBLIC_APPROVED", verification: str = "HUMAN_VERIFIED", meth: str = "methodology/metadata_methodology.md"):
    register_publication(
        conn,
        publication_id=pub_id,
        title=title,
        description="Draft publication for gate testing.",
        category_id="judgment_metadata",
        responsible_component="02-judgment-metadata",
        data_classification=classification,
        verification_status=verification,
        methodology_reference=meth,
        release_formats=["JSON"],
        is_synthetic=False,
    )


def test_23_unapproved_publication_blocked(db_conn: sqlite3.Connection):
    _create_draft(db_conn, "PUB-UNAPP-1", "Unapproved Draft 1")
    with pytest.raises(PublicationGateError):
        transition_publication_status(db_conn, "PUB-UNAPP-1", "PUBLISHED", "role_a")


def test_24_incomplete_approval_record_rejected(db_conn: sqlite3.Connection):
    _create_draft(db_conn, "PUB-INC-1", "Incomplete Approval")
    with pytest.raises(PublicationGateError):
        record_human_approval(db_conn, "PUB-INC-1", "reviewer_role", "APPROVED", "0.1.0", checklist_passed=False)


def test_25_missing_methodology_blocks_publish(db_conn: sqlite3.Connection):
    _create_draft(db_conn, "PUB-NOMETH-1", "Missing Methodology", meth="")
    for st in ["SOURCE_VALIDATION", "DATA_QUALITY_REVIEW", "PRIVACY_REVIEW", "LEGAL_AND_CONTEXT_REVIEW", "HUMAN_APPROVAL"]:
        transition_publication_status(db_conn, "PUB-NOMETH-1", st, "role_a")
    record_human_approval(db_conn, "PUB-NOMETH-1", "reviewer_role", "APPROVED", "0.1.0", True)
    with pytest.raises(PublicationGateError, match="methodology_reference"):
        transition_publication_status(db_conn, "PUB-NOMETH-1", "APPROVED_FOR_PUBLICATION", "role_a")


def test_26_restricted_classification_blocks_publish(db_conn: sqlite3.Connection):
    _create_draft(db_conn, "PUB-REST-1", "Restricted Doc", classification="RESTRICTED")
    for st in ["SOURCE_VALIDATION", "DATA_QUALITY_REVIEW", "PRIVACY_REVIEW", "LEGAL_AND_CONTEXT_REVIEW", "HUMAN_APPROVAL"]:
        transition_publication_status(db_conn, "PUB-REST-1", st, "role_a")
    record_human_approval(db_conn, "PUB-REST-1", "reviewer_role", "APPROVED", "0.1.0", True)
    with pytest.raises(PublicationGateError, match="RESTRICTED"):
        transition_publication_status(db_conn, "PUB-REST-1", "APPROVED_FOR_PUBLICATION", "role_a")


def test_27_ai_suggested_cannot_publish_without_human_verification_status(db_conn: sqlite3.Connection):
    _create_draft(db_conn, "PUB-AI-1", "AI Suggested Only", verification="AI_SUGGESTED")
    now = utc_now_iso()
    with transaction(db_conn):
        db_conn.execute(
            "INSERT INTO public_source_references (source_id, source_title, issuing_institution, source_type, official_url, document_identifier, source_hash, retrieval_date_utc, verification_status) VALUES ('SRC-AI-1', 'Src', 'MA RI', 'OFFICIAL', 'https://example.go.id/1', 'DOC-AI-1', ?, ?, 'SOURCE_VERIFIED')",
            (compute_sha256_text("ai"), now),
        )
        db_conn.execute(
            "INSERT INTO provenance_records (provenance_id, publication_id, source_id, upstream_component, extraction_method, transformation_notes, verified_flag) VALUES ('PR-AI-1', 'PUB-AI-1', 'SRC-AI-1', '03-legal-annotation', 'AI_ASSISTED', 'Test', 0)"
        )
        db_conn.execute(
            "INSERT INTO privacy_assessments (assessment_id, publication_id, automated_scan_passed, human_review_passed, findings_json, assessor_role_id) VALUES ('PA-AI-1', 'PUB-AI-1', 1, 1, '[]', 'priv_role')"
        )
    record_human_approval(db_conn, "PUB-AI-1", "reviewer_role", "APPROVED", "0.1.0", True)
    for st in ["SOURCE_VALIDATION", "DATA_QUALITY_REVIEW", "PRIVACY_REVIEW", "LEGAL_AND_CONTEXT_REVIEW", "HUMAN_APPROVAL"]:
        transition_publication_status(db_conn, "PUB-AI-1", st, "role_a")
    with pytest.raises(PublicationGateError, match="AI_SUGGESTED"):
        transition_publication_status(db_conn, "PUB-AI-1", "APPROVED_FOR_PUBLICATION", "role_a")


def test_28_duplicate_publication_detection(db_conn: sqlite3.Connection):
    with pytest.raises(DuplicatePublicationError):
        _create_draft(db_conn, "PUB-DUP-1", "Synthetic Judgment Metadata Sample (Demo)")


def test_29_publication_version_history_recorded(db_conn: sqlite3.Connection):
    versions = db_conn.execute("SELECT * FROM publication_versions WHERE publication_id = 'PUB-SYN-001'").fetchall()
    assert len(versions) >= 1
    assert versions[0]["version_number"] == "0.1.0"


def test_30_invalid_lifecycle_jump_blocked(db_conn: sqlite3.Connection):
    _create_draft(db_conn, "PUB-JMP-1", "Jump Test")
    with pytest.raises(PublicationGateError, match="Invalid transition"):
        transition_publication_status(db_conn, "PUB-JMP-1", "HUMAN_APPROVAL", "role_a")


def test_31_correction_report_registration_and_transitions(db_conn: sqlite3.Connection):
    fb_id = submit_correction_report(
        db_conn, "PUB-SYN-001", "incorrect_metadata", "Synthetic date format check.", version_affected="0.1.0"
    )
    assert fb_id.startswith("FB-")
    for nxt in ["UNDER_REVIEW", "VALIDATED", "CORRECTION_REQUIRED", "CORRECTED", "CLOSED"]:
        status = transition_correction_status(db_conn, fb_id, nxt, "editor_role", f"Moved to {nxt}")
        assert status == nxt


def test_32_invalid_correction_transition_blocked(db_conn: sqlite3.Connection):
    fb_id = submit_correction_report(db_conn, "PUB-SYN-001", "broken_source_link", "Broken link report.")
    with pytest.raises(CorrectionWorkflowError):
        transition_correction_status(db_conn, fb_id, "CLOSED", "editor_role", "Skip review")


def test_33_withdrawal_workflow_and_record(db_conn: sqlite3.Connection):
    wd_id = withdraw_publication(db_conn, "PUB-SYN-001", "Withdrawn for scheduled revision", "governance_lead_role")
    assert wd_id.startswith("WD-")
    pub = db_conn.execute("SELECT publication_status FROM publications WHERE publication_id = 'PUB-SYN-001'").fetchone()
    assert pub["publication_status"] == "WITHDRAWN"
    # Terminal state cannot be re-published directly
    with pytest.raises(PublicationGateError):
        transition_publication_status(db_conn, "PUB-SYN-001", "PUBLISHED", "governance_lead_role")
