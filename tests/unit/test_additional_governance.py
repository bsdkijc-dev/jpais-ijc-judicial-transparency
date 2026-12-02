"""Additional governance, referential integrity, CLI, and edge-case tests."""

import sqlite3
import pytest
from click.testing import CliRunner

from src.catalogue.manager import list_public_catalogue
from src.cli.main import cli
from src.core.exceptions import CorrectionWorkflowError, PublicationGateError
from src.correction.manager import submit_correction_report
from src.database.connection import transaction, utc_now_iso
from src.privacy.gate import PrivacyGate
from src.provenance.resolver import compute_sha256_text, resolve_publication_provenance
from src.publication.lifecycle import register_publication, withdraw_publication


def test_47_cross_component_provenance(db_conn: sqlite3.Connection):
    rows = resolve_publication_provenance(db_conn, "PUB-SYN-001")
    assert rows[0]["upstream_component"] == "02-judgment-metadata"


def test_48_error_handling_unknown_publication(db_conn: sqlite3.Connection):
    with pytest.raises(CorrectionWorkflowError):
        submit_correction_report(db_conn, "PUB-NONEXISTENT", "incorrect_metadata", "Test error handling")


def test_49_stale_publication_version_superseding(db_conn: sqlite3.Connection):
    register_publication(
        db_conn, "PUB-NEW-2", "Superseded Target", "Newer version.", "judgment_metadata",
        "02-judgment-metadata", "PUBLIC_SYNTHETIC", "SYNTHETIC", "methodology/metadata_methodology.md", ["JSON"], is_synthetic=True
    )
    wd_id = withdraw_publication(db_conn, "PUB-SYN-001", "Superseded by v0.2.0", "governance_lead", superseded_by_id="PUB-NEW-2")
    assert wd_id.startswith("WD-")
    st = db_conn.execute("SELECT publication_status FROM publications WHERE publication_id = 'PUB-SYN-001'").fetchone()[0]
    assert st == "SUPERSEDED"


def test_50_misleading_publication_status_blocked(db_conn: sqlite3.Connection):
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            """
            INSERT INTO publications (
                publication_id, title, description, category_id, responsible_component,
                data_classification, verification_status, publication_status, current_version,
                methodology_reference, release_formats
            ) VALUES ('PUB-BAD-ST', 'Bad Status', 'Invalid status check', 'judgment_metadata', '02-judgment-metadata', 'PUBLIC_APPROVED', 'HUMAN_VERIFIED', 'FAKE_PUBLISHED', '0.1.0', 'm.md', '["JSON"]')
            """
        )


def test_51_public_catalogue_completeness(db_conn: sqlite3.Connection):
    items = list_public_catalogue(db_conn)
    assert len(items) >= 1
    required_keys = {
        "publication_id", "title", "description", "category_id", "responsible_component",
        "data_classification", "verification_status", "publication_status", "current_version",
        "methodology_reference", "release_formats"
    }
    assert required_keys.issubset(items[0].keys())


def test_52_unsupported_legal_claim_neutrality_check():
    res = PrivacyGate().scan_record({"note": "Claiming binding precedent from citation count alone."})
    assert res.passed is False


def test_53_database_referential_integrity_fk(db_conn: sqlite3.Connection):
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            "INSERT INTO human_approvals (approval_id, publication_id, reviewer_role_id, decision, release_version, checklist_passed) VALUES ('APP-BAD', 'PUB-MISSING', 'role', 'APPROVED', '0.1.0', 1)"
        )


def test_54_cli_overview_and_catalogue(seeded_db_path):
    runner = CliRunner()
    res1 = runner.invoke(cli, ["overview", "--db-path", str(seeded_db_path)])
    assert res1.exit_code == 0
    assert "approved_public_products" in res1.output

    res2 = runner.invoke(cli, ["catalogue", "--db-path", str(seeded_db_path)])
    assert res2.exit_code == 0
    assert "PUB-SYN-001" in res2.output
