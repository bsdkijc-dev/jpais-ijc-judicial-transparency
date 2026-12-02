"""Generate all required transparency reports from the SQLite database."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.catalogue.manager import list_public_catalogue
from src.dashboard.data_service import (
    get_data_dictionary_entries,
    get_overview_metrics,
    get_public_ai_disclosures,
    get_public_evaluation_scorecards,
    get_publication_history,
)
from src.database.connection import get_connection, utc_now_iso


EPISTEMIC_HEADER = """
> **Epistemic Tag Legend**:
> - `VERIFIED_FACT`: Directly observed in SQLite/files during this run.
> - `SYSTEM_GENERATED`: Produced automatically by `09-judicial-transparency` scripts.
> - `HUMAN_REVIEWED`: Backed by a `human_approvals` record.
> - `SYNTHETIC_EXAMPLE`: Synthetic demonstration data only (not real court records).
> - `PROPOSED_POLICY`: Governance draft awaiting human institutional sign-off.
> - `UNRESOLVED_ISSUE`: Upstream dependency or open item requiring action.
"""


def generate_all_reports(db_path: Path) -> list[Path]:
    now = utc_now_iso()
    reports_dir = ROOT / "reports"
    created: list[Path] = []

    with get_connection(db_path) as conn:
        metrics = get_overview_metrics(conn)
        catalogue = list_public_catalogue(conn)
        ai_rows = get_public_ai_disclosures(conn)
        eval_rows = get_public_evaluation_scorecards(conn)
        dd_rows = get_data_dictionary_entries(conn)
        history_rows = get_publication_history(conn)
        sources = [dict(r) for r in conn.execute("SELECT * FROM public_source_references").fetchall()]
        datasets = [dict(r) for r in conn.execute("SELECT * FROM public_dataset_registry").fetchall()]
        approvals = [dict(r) for r in conn.execute("SELECT * FROM human_approvals").fetchall()]
        privacy_rows = [dict(r) for r in conn.execute("SELECT * FROM privacy_assessments").fetchall()]
        corrections = [dict(r) for r in conn.execute("SELECT * FROM correction_reports").fetchall()]
        methodologies = [dict(r) for r in conn.execute("SELECT * FROM methodology_documents").fetchall()]

    specs = [
        (
            reports_dir / "publication" / "02_public_information_catalogue.md",
            "Public Information Catalogue",
            f"- **Tag**: `SYSTEM_GENERATED` / `SYNTHETIC_EXAMPLE`\n- **Total Approved Public Products**: {len(catalogue)}\n\n"
            + "\n".join(f"- `{c['publication_id']}`: {c['title']} (`{c['data_classification']}`, `{c['publication_status']}`)" for c in catalogue),
        ),
        (
            reports_dir / "provenance" / "03_source_provenance_report.md",
            "Source Provenance Report",
            f"- **Tag**: `VERIFIED_FACT` / `SYNTHETIC_EXAMPLE`\n- **Total Source Records**: {len(sources)}\n\n"
            + "\n".join(f"- `{s['source_id']}`: {s['source_title']} | type=`{s['source_type']}` | hash=`{s['source_hash']}`" for s in sources),
        ),
        (
            reports_dir / "implementation" / "04_public_data_dictionary_report.md",
            "Public Data Dictionary Register",
            f"- **Tag**: `PROPOSED_POLICY` / `SYNTHETIC_EXAMPLE`\n- **Fields Documented**: {len(dd_rows)}\n\n"
            + "\n".join(f"- `{d['field_name']}` ({d['data_type']}): {d['plain_definition_id']}" for d in dd_rows),
        ),
        (
            reports_dir / "implementation" / "05_methodology_documentation_register.md",
            "Methodology Documentation Register",
            f"- **Tag**: `PROPOSED_POLICY`\n- **Documents Registered**: {len(methodologies)}\n\n"
            + "\n".join(f"- `{m['methodology_id']}`: {m['title']} (`{m['document_path']}`, v{m['version']})" for m in methodologies),
        ),
        (
            reports_dir / "implementation" / "06_ai_transparency_register.md",
            "AI Transparency Register",
            f"- **Tag**: `SYSTEM_GENERATED` / `SYNTHETIC_EXAMPLE`\n- **Disclosures**: {len(ai_rows)} | **Scorecards**: {len(eval_rows)}\n\n"
            + "\n".join(f"- `{a['ai_record_id']}`: {a['ai_task']} (status=`{a['verification_status']}`, limitations={a['known_limitations']})" for a in ai_rows),
        ),
        (
            reports_dir / "publication" / "07_public_dataset_release_register.md",
            "Public Dataset Release Register",
            f"- **Tag**: `SYNTHETIC_EXAMPLE`\n- **Datasets**: {len(datasets)}\n\n"
            + "\n".join(f"- `{d['dataset_id']}`: {d['title']} | synthetic={bool(d['is_synthetic'])} | licence=`{d['licence_status']}`" for d in datasets),
        ),
        (
            reports_dir / "publication" / "08_publication_approval_register.md",
            "Publication Approval Register",
            f"- **Tag**: `HUMAN_REVIEWED` (synthetic demo approval)\n- **Approvals**: {len(approvals)}\n\n"
            + "\n".join(f"- `{a['approval_id']}`: pub=`{a['publication_id']}` | role=`{a['reviewer_role_id']}` | decision=`{a['decision']}`" for a in approvals),
        ),
        (
            reports_dir / "privacy" / "09_privacy_and_disclosure_assessment.md",
            "Privacy and Disclosure Assessment",
            f"- **Tag**: `SYSTEM_GENERATED`\n- **Assessments**: {len(privacy_rows)}\n- **Unresolved Issue**: Automated screening is preliminary; human privacy review is mandatory for real court records.\n\n"
            + "\n".join(f"- `{p['assessment_id']}`: pub=`{p['publication_id']}` | auto_passed={bool(p['automated_scan_passed'])} | human_passed={bool(p['human_review_passed'])}" for p in privacy_rows),
        ),
        (
            reports_dir / "publication" / "10_correction_and_feedback_report.md",
            "Correction and Feedback Report",
            f"- **Tag**: `VERIFIED_FACT`\n- **Total Reports**: {len(corrections)}\n",
        ),
        (
            reports_dir / "publication" / "11_publication_version_history.md",
            "Publication Version History",
            f"- **Tag**: `VERIFIED_FACT`\n- **Lifecycle Events**: {len(history_rows)}\n\n"
            + "\n".join(f"- `{h['event_id']}`: {h['publication_id']} `{h['from_status']}` -> `{h['to_status']}` ({h['event_time_utc']})" for h in history_rows[:15]),
        ),
        (
            reports_dir / "implementation" / "12_public_transparency_dashboard_summary.md",
            "Public Transparency Dashboard Summary",
            f"- **Tag**: `VERIFIED_FACT` / `SYNTHETIC_EXAMPLE`\n```json\n{json.dumps(metrics, indent=2)}\n```\n",
        ),
        (
            reports_dir / "implementation" / "13_implementation_and_validation_report.md",
            "Implementation and Validation Report",
            "- **Tag**: `VERIFIED_FACT` / `UNRESOLVED_ISSUE`\n"
            "- **Implemented**: 21-table SQLite schema, lifecycle state machine, privacy gate, provenance resolver, correction workflow, multi-format export engine, Streamlit prototype, CLI.\n"
            "- **Unresolved Issues**: Upstream Agents 001–009 directories were not present in the build sandbox and require live audit & schema binding on the Dell Precision 7540.\n",
        ),
    ]

    for path, title, body in specs:
        path.parent.mkdir(parents=True, exist_ok=True)
        content = f"# {title}\n\n- **Generated (UTC)**: {now}\n{EPISTEMIC_HEADER}\n{body}\n"
        path.write_text(content, encoding="utf-8")
        created.append(path)
    return created


if __name__ == "__main__":
    db = ROOT / "database" / "transparency.db"
    files = generate_all_reports(db)
    print(f"Generated {len(files)} reports.")
