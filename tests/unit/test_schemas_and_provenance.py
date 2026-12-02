"""Unit tests for schemas, provenance, hashes, configs, and dictionaries."""

import json
import sqlite3
from pathlib import Path
import jsonschema
import pytest

from src.core.config import PACKAGE_ROOT, get_all_configs
from src.core.exceptions import ProvenanceError
from src.provenance.resolver import (
    compute_sha256_text,
    resolve_publication_provenance,
    validate_official_url,
    verify_sha256_hash,
    verify_source_reference,
)


def test_01_publication_schema_validation():
    schema = json.loads((PACKAGE_ROOT / "schemas" / "publication.schema.json").read_text(encoding="utf-8"))
    valid = {
        "publication_id": "PUB-TEST-001",
        "title": "Test Publication Title",
        "description": "Valid description for schema test.",
        "information_category": "judgment_metadata",
        "source_references": ["SRC-001"],
        "responsible_project_component": "02-judgment-metadata",
        "data_classification": "PUBLIC_SYNTHETIC",
        "verification_status": "SYNTHETIC",
        "publication_status": "DRAFT",
        "publication_version": "0.1.0",
        "methodology_reference": "methodology/metadata_methodology.md",
        "privacy_assessment": "PENDING",
        "correction_contact_or_process": "correction_reports_register",
        "release_format": ["JSON"],
    }
    jsonschema.validate(instance=valid, schema=schema)


def test_02_source_provenance_resolution(db_conn: sqlite3.Connection):
    rows = resolve_publication_provenance(db_conn, "PUB-SYN-001")
    assert len(rows) == 1
    assert rows[0]["source_id"] == "SRC-SYN-001"


def test_03_invalid_source_references():
    errs = verify_source_reference({
        "source_title": "",
        "issuing_institution": "",
        "document_identifier": "",
        "source_hash": "bad_hash",
        "source_type": "UNKNOWN",
        "official_url": "ftp://invalid",
    })
    assert len(errs) >= 5


def test_04_source_hash_verification():
    digest = compute_sha256_text("Putusan Nomor 123")
    assert verify_sha256_hash("Putusan Nomor 123", digest) is True
    assert verify_sha256_hash("Putusan Nomor 124", digest) is False
    assert verify_sha256_hash("Putusan Nomor 123", "not-a-sha256") is False


def test_05_dataset_versioning(db_conn: sqlite3.Connection):
    db_conn.execute(
        "INSERT INTO public_dataset_versions (dataset_version_id, dataset_id, version_number, record_count, sha256_hash, file_path) VALUES ('DV-1', 'DS-SYN-001', '0.1.0', 1, ?, 'datasets/synthetic/demo.json')",
        (compute_sha256_text("v1"),),
    )
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            "INSERT INTO public_dataset_versions (dataset_version_id, dataset_id, version_number, record_count, sha256_hash, file_path) VALUES ('DV-2', 'DS-SYN-001', '0.1.0', 1, ?, 'datasets/synthetic/demo.json')",
            (compute_sha256_text("v1"),),
        )


def test_06_public_private_classification_check(db_conn: sqlite3.Connection):
    with pytest.raises(sqlite3.IntegrityError):
        db_conn.execute(
            """
            INSERT INTO publications (
                publication_id, title, description, category_id, responsible_component,
                data_classification, verification_status, publication_status, current_version,
                methodology_reference, release_formats
            ) VALUES ('PUB-BAD-CLS', 'Bad', 'Bad class test', 'judgment_metadata', '02-judgment-metadata', 'SECRET_CLASS', 'UNVERIFIED', 'DRAFT', '0.1.0', 'm.md', '["JSON"]')
            """
        )


def test_07_broken_official_source_link_detection():
    errs = verify_source_reference({
        "source_title": "Putusan X",
        "issuing_institution": "MA RI",
        "document_identifier": "123/Pdt/2026",
        "source_hash": compute_sha256_text("x"),
        "source_type": "OFFICIAL",
        "official_url": "https://putusan3.mahkamahagung.go.id/direktori/putusan/123.html",
        "verification_status": "BROKEN_LINK",
    })
    assert "Source link marked as BROKEN_LINK" in errs


def test_08_inaccurate_citation_url_rejected():
    assert validate_official_url("not-a-url", "OFFICIAL") is False
    assert validate_official_url(None, "OFFICIAL") is False
    assert validate_official_url("https://putusan3.mahkamahagung.go.id/direktori/putusan/abc.html", "OFFICIAL") is True


def test_09_data_dictionary_consistency(db_conn: sqlite3.Connection):
    rows = db_conn.execute("SELECT * FROM data_dictionary").fetchall()
    assert len(rows) >= 3
    for r in rows:
        assert r["plain_definition_id"] and r["plain_definition_en"]
        assert r["synthetic_example"]


def test_10_methodology_versioning_and_config_validation(db_conn: sqlite3.Connection):
    meths = db_conn.execute("SELECT * FROM methodology_documents").fetchall()
    assert len(meths) == 7
    cfgs = get_all_configs()
    assert cfgs["transparency"]["local_only"]["allow_external_auto_publish"] is False
    assert cfgs["publication"]["lifecycle"]["require_human_approval_for_publish"] is True


def test_11_missing_provenance_raises_error(db_conn: sqlite3.Connection):
    with pytest.raises(ProvenanceError):
        resolve_publication_provenance(db_conn, "PUB-DOES-NOT-EXIST")
