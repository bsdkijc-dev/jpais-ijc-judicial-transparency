"""Initialise SQLite database and seed categories, data dictionary, methodologies, and synthetic demo records."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yaml
from src.approval.workflow import record_human_approval
from src.core.config import PACKAGE_ROOT
from src.database.connection import get_connection, initialise_database, transaction, utc_now_iso
from src.provenance.resolver import compute_sha256_text
from src.publication.lifecycle import register_publication, transition_publication_status


def seed_database(db_path: Path) -> None:
    initialise_database(db_path)
    cats_yaml = yaml.safe_load((PACKAGE_ROOT / "catalogue" / "public_information_categories.yaml").read_text(encoding="utf-8"))
    now = utc_now_iso()

    with get_connection(db_path) as conn:
        with transaction(conn):
            for c in cats_yaml["categories"]:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO publication_categories (category_id, name_id, name_en, description, created_at_utc)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (c["category_id"], c["name_id"], c["name_en"], c["description"], now),
                )

            # Seed methodology documents
            for idx, md in enumerate(sorted((PACKAGE_ROOT / "methodology").glob("*.md")), start=1):
                content = md.read_text(encoding="utf-8")
                conn.execute(
                    """
                    INSERT OR IGNORE INTO methodology_documents (
                        methodology_id, component_name, title, version, process_types, document_path, content_hash, publication_status, updated_at_utc
                    ) VALUES (?, ?, ?, '0.1.0', 'MANUAL,RULE_BASED,AI_ASSISTED', ?, ?, 'PUBLISHED', ?)
                    """,
                    (f"METH-{idx:03d}", md.stem, md.stem.replace("_", " ").title(), f"methodology/{md.name}", compute_sha256_text(content), now),
                )

            # Seed sample data dictionary entries
            dict_entries = [
                (
                    "DD-001", "metadata", "document_identifier",
                    "Nomor atau kode unik putusan pengadilan.",
                    "Unique court decision identifier.",
                    "Canonical string identifier assigned by the issuing court.",
                    "string", "Non-empty alphanumeric/slash/hyphen",
                    "02-judgment-metadata", "RULE_BASED", "Trim whitespace, uppercase court prefix",
                    "SOURCE_VERIFIED", "OCR noise on legacy scanned PDFs", "SYN-PUT-2026-0001/Pdt.G/PN.Jkt.Pst"
                ),
                (
                    "DD-002", "metadata", "judgment_date",
                    "Tanggal putusan diucapkan oleh majelis hakim.",
                    "Date the judgment was pronounced.",
                    "ISO-8601 calendar date (YYYY-MM-DD).",
                    "date", "YYYY-MM-DD or NULL",
                    "02-judgment-metadata", "RULE_BASED", "Convert Indonesian month names to ISO-8601",
                    "SOURCE_VERIFIED", "Zero-imputation: missing dates remain NULL", "2026-05-14"
                ),
                (
                    "DD-003", "annotation", "annotation_category",
                    "Pengelompokan bagian putusan: dalil, fakta, pertimbangan hakim, amar, atau saran AI.",
                    "Structural category separating party claims, facts, judicial reasoning, and AI suggestions.",
                    "Controlled enum for legal annotation spans.",
                    "enum", "PARTY_ALLEGATION|COURT_ESTABLISHED_FACT|JUDICIAL_REASONING|DISPOSITION|AI_SUGGESTION",
                    "03-legal-annotation", "HYBRID", "Strict enum mapping",
                    "HUMAN_VERIFIED", "AI_SUGGESTION cannot be marked VERIFIED without human approval", "JUDICIAL_REASONING (SYNTHETIC)"
                ),
            ]
            for row in dict_entries:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO data_dictionary (
                        field_id, domain_group, field_name, plain_definition_id, plain_definition_en,
                        technical_definition, data_type, allowed_values, field_source, extraction_method,
                        normalisation_rules, verification_requirements, known_limitations, synthetic_example, updated_at_utc
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (*row, now),
                )

        # Seed a complete SYNTHETIC publication through all gates
        existing = conn.execute("SELECT 1 FROM publications WHERE publication_id = 'PUB-SYN-001'").fetchone()
        if not existing:
            src_hash = compute_sha256_text("SYNTHETIC_SAMPLE_JUDGMENT_001")
            with transaction(conn):
                conn.execute(
                    """
                    INSERT INTO public_source_references (
                        source_id, source_title, issuing_institution, source_type, official_url,
                        document_identifier, publication_date, judgment_date, source_hash,
                        retrieval_date_utc, verification_status, created_at_utc
                    ) VALUES (?, ?, ?, 'SYNTHETIC', NULL, ?, '2026-05-15', '2026-05-14', ?, ?, 'SYNTHETIC', ?)
                    """,
                    ("SRC-SYN-001", "Synthetic Commercial Contract Dispute (Demo)", "PN Jakarta Pusat (Synthetic)", "SYN-PUT-2026-0001", src_hash, now, now),
                )
            register_publication(
                conn,
                publication_id="PUB-SYN-001",
                title="Synthetic Judgment Metadata Sample (Demo)",
                description="Demonstrates privacy-screened judicial metadata using synthetic records only.",
                category_id="synthetic_benchmark_datasets",
                responsible_component="02-judgment-metadata",
                data_classification="PUBLIC_SYNTHETIC",
                verification_status="SYNTHETIC",
                methodology_reference="methodology/metadata_methodology.md",
                release_formats=["CSV", "JSON", "JSON-LD"],
                is_synthetic=True,
                version="0.1.0",
                actor_role_id="init_script",
            )
            with transaction(conn):
                conn.execute(
                    """
                    INSERT INTO provenance_records (
                        provenance_id, publication_id, source_id, upstream_component, extraction_method,
                        transformation_notes, verified_flag, created_at_utc
                    ) VALUES (?, 'PUB-SYN-001', 'SRC-SYN-001', '02-judgment-metadata', 'RULE_BASED', 'Synthetic fixture for MVP validation', 1, ?)
                    """,
                    ("PROV-SYN-001", now),
                )
                conn.execute(
                    """
                    INSERT INTO public_information_records (
                        record_id, publication_id, source_id, court_name, court_level, jurisdiction,
                        case_type, legal_domain, judgment_date, procedural_stage, legal_issue,
                        legal_provision, summary_text, data_classification, verification_status, is_synthetic, created_at_utc
                    ) VALUES (?, 'PUB-SYN-001', 'SRC-SYN-001', 'PN Jakarta Pusat (Sintetis)', 'FIRST_INSTANCE', 'Perdata', 'Wanprestasi', 'Hukum Perdata', '2026-05-14', 'Putusan Akhir', 'Keterlambatan penyerahan barang (Sintetis)', 'Pasal 1243 KUHPerdata', 'Ringkasan sintetis untuk demonstrasi transparansi metadata putusan.', 'PUBLIC_SYNTHETIC', 'SYNTHETIC', 1, ?)
                    """,
                    ("REC-SYN-001", now),
                )
                conn.execute(
                    """
                    INSERT INTO public_dataset_registry (
                        dataset_id, publication_id, title, description, is_synthetic, licence_status, privacy_status, release_status, created_at_utc
                    ) VALUES ('DS-SYN-001', 'PUB-SYN-001', 'Synthetic Metadata Demo Dataset', 'Synthetic demo records only.', 1, 'UNSPECIFIED_PENDING_VERIFICATION', 'PASSED', 'PUBLISHED', ?)
                    """,
                    (now,),
                )
                conn.execute(
                    """
                    INSERT INTO privacy_assessments (
                        assessment_id, publication_id, automated_scan_passed, human_review_passed, findings_json, assessor_role_id, assessed_at_utc
                    ) VALUES ('PRIV-SYN-001', 'PUB-SYN-001', 1, 1, '[]', 'privacy_reviewer_role', ?)
                    """,
                    (now,),
                )
                conn.execute(
                    """
                    INSERT INTO ai_transparency_records (
                        ai_record_id, publication_id, ai_task, model_or_method, dataset_scope, human_reviewed, verification_status, known_limitations, disclaimer_text, created_at_utc
                    ) VALUES ('AI-SYN-001', 'PUB-SYN-001', 'Synthetic classification demo', 'Rule-based + synthetic placeholder', '1 synthetic demo record', 1, 'SYNTHETIC', 'Synthetic demonstration only; not real court data.', 'AI outputs are analytical aids and not official court findings.', ?)
                    """,
                    (now,),
                )
                conn.execute(
                    """
                    INSERT INTO evaluation_publications (
                        eval_pub_id, publication_id, framework_version, benchmark_version, benchmark_type,
                        scorecard_domain, metrics_json, limitations, failure_modes, human_review_status, evaluation_date_utc
                    ) VALUES ('EVAL-SYN-001', 'PUB-SYN-001', '0.1.0', 'syn-bench-v0.1', 'SYNTHETIC', 'metadata_extraction', '{"f1_synthetic": 0.0, "note": "Synthetic placeholder awaiting Agent 009 integration"}', 'Synthetic benchmark only; does not prove real-world legal accuracy.', 'Upstream Agent 009 not present in sandbox.', 'HUMAN_VERIFIED', ?)
                    """,
                    (now,),
                )
            record_human_approval(conn, "PUB-SYN-001", "governance_lead_role", "APPROVED", "0.1.0", True, "Synthetic demo approved for local prototype")
            for st in ["SOURCE_VALIDATION", "DATA_QUALITY_REVIEW", "PRIVACY_REVIEW", "LEGAL_AND_CONTEXT_REVIEW", "HUMAN_APPROVAL", "APPROVED_FOR_PUBLICATION", "PUBLISHED"]:
                transition_publication_status(conn, "PUB-SYN-001", st, "governance_lead_role", reason="Initial synthetic demo seeding")


if __name__ == "__main__":
    db = PACKAGE_ROOT / "database" / "transparency.db"
    seed_database(db)
    print(f"Database initialised and seeded at {db}")
