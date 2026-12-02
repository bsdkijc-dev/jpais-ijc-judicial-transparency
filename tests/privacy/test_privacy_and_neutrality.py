"""Privacy, neutrality, AI disclosure, and synthetic-labelling tests."""

import sqlite3
import pytest

from src.approval.workflow import record_human_approval
from src.core.exceptions import PrivacyGateError
from src.dashboard.data_service import get_public_ai_disclosures
from src.privacy.gate import PrivacyGate


def test_12_privacy_screening_passes_clean_record():
    res = PrivacyGate().scan_record({"title": "Putusan Perdata Umum", "summary": "Sengketa kontrak komersial sintetis."})
    assert res.passed is True
    assert res.findings == []


def test_13_restricted_field_leakage_blocked():
    res = PrivacyGate().scan_record({"title": "Demo", "reviewer_email": "secret@example.org", "api_key": "tok_123"})
    assert res.passed is False
    assert any("Restricted field leakage" in f for f in res.findings)


def test_14_unredacted_nik_detection():
    res = PrivacyGate().scan_record({"summary": "Tergugat memiliki NIK 3171012345678901."})
    assert res.passed is False
    assert any("16-digit NIK" in f for f in res.findings)


def test_15_unredacted_phone_and_email_detection():
    res = PrivacyGate().scan_record({"summary": "Hubungi 081234567890 atau user@contoh.id."})
    assert res.passed is False
    assert len(res.findings) >= 2


def test_16_minor_protection_keyword_flagged():
    res = PrivacyGate().scan_record({"summary": "Perkara melibatkan identitas anak dalam persidangan."})
    assert res.passed is False
    assert any("Minor/vulnerable-person" in f for f in res.findings)


def test_17_neutrality_judge_ranking_blocked():
    res = PrivacyGate().scan_record({"summary": "Analisis peringkat hakim terbaik dan terburuk."})
    assert res.passed is False
    assert any("Neutrality violation" in f for f in res.findings)


def test_18_reviewer_privacy_enforced_in_approval(db_conn: sqlite3.Connection):
    with pytest.raises(PrivacyGateError):
        record_human_approval(db_conn, "PUB-SYN-001", "budi.santoso@example.com", "APPROVED", "0.1.0", True)


def test_19_ai_disclosure_completeness(db_conn: sqlite3.Connection):
    disclosures = get_public_ai_disclosures(db_conn)
    assert len(disclosures) >= 1
    d = disclosures[0]
    assert d["ai_task"]
    assert d["model_or_method"]
    assert d["known_limitations"]
    assert d["disclaimer_text"]


def test_20_synthetic_dataset_labelling(db_conn: sqlite3.Connection):
    row = db_conn.execute("SELECT is_synthetic, data_classification, verification_status FROM publications WHERE publication_id = 'PUB-SYN-001'").fetchone()
    assert row["is_synthetic"] == 1
    assert row["data_classification"] == "PUBLIC_SYNTHETIC"
    assert row["verification_status"] == "SYNTHETIC"


def test_21_data_minimisation_schema_rejects_extra_fields():
    import json
    import jsonschema
    from src.core.config import PACKAGE_ROOT

    schema = json.loads((PACKAGE_ROOT / "schemas" / "approval.schema.json").read_text(encoding="utf-8"))
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            instance={
                "approval_id": "APP-1",
                "publication_id": "PUB-1",
                "reviewer_role_id": "role_1",
                "decision": "APPROVED",
                "approval_date": "2026-12-02T00:00:00Z",
                "release_version": "0.1.0",
                "checklist_passed": True,
                "private_home_address": "Jl. Rahasia No. 1",
            },
            schema=schema,
        )


def test_22_preliminary_notice_always_present():
    res = PrivacyGate().scan_record({"title": "Clean"})
    assert "does not replace human review" in res.preliminary_notice
