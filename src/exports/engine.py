"""Provenance-preserving public export engine (CSV, JSON, JSON-LD, Markdown, PDF, RDF/Turtle)."""

import csv
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Dict, List

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from src.core.exceptions import ExportValidationError
from src.database.connection import transaction, utc_now_iso, write_audit_log
from src.provenance.resolver import compute_sha256_text, resolve_publication_provenance


ALLOWED_EXPORT_PUBLIC_STATUSES = {"APPROVED_FOR_PUBLICATION", "PUBLISHED", "PERIODIC_REVIEW"}


def _validate_export_eligibility(conn: sqlite3.Connection, publication_id: str, licence_status: str) -> Dict[str, Any]:
    pub = conn.execute("SELECT * FROM publications WHERE publication_id = ?", (publication_id,)).fetchone()
    if not pub:
        raise ExportValidationError(f"Publication not found: {publication_id}")
    if pub["publication_status"] not in ALLOWED_EXPORT_PUBLIC_STATUSES:
        raise ExportValidationError(
            f"Publication {publication_id} is in status {pub['publication_status']} and cannot be exported"
        )
    if pub["data_classification"] in {"RESTRICTED", "INTERNAL_RESEARCH"}:
        raise ExportValidationError(f"Cannot export {pub['data_classification']} publication")
    if not licence_status or licence_status.strip() == "":
        raise ExportValidationError("licence_status must be explicitly declared or set to UNSPECIFIED_PENDING_VERIFICATION")
    if licence_status.startswith("CC-") and pub["verification_status"] == "UNVERIFIED":
        raise ExportValidationError("Cannot assign an open licence to an UNVERIFIED publication")

    provenance = resolve_publication_provenance(conn, publication_id)
    records = conn.execute(
        "SELECT * FROM public_information_records WHERE publication_id = ? ORDER BY record_id",
        (publication_id,),
    ).fetchall()
    return {
        "publication": dict(pub),
        "provenance": provenance,
        "records": [dict(r) for r in records],
        "licence_status": licence_status,
    }


def export_publication(
    conn: sqlite3.Connection,
    publication_id: str,
    export_format: str,
    output_dir: Path | str,
    licence_status: str = "UNSPECIFIED_PENDING_VERIFICATION",
) -> Path:
    bundle = _validate_export_eligibility(conn, publication_id, licence_status)
    pub = bundle["publication"]
    provenance = bundle["provenance"]
    records = bundle["records"]

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fmt = export_format.upper()
    now = utc_now_iso()

    metadata_header = {
        "publication_id": pub["publication_id"],
        "version": pub["current_version"],
        "title": pub["title"],
        "data_classification": pub["data_classification"],
        "verification_status": pub["verification_status"],
        "publication_status": pub["publication_status"],
        "methodology_reference": pub["methodology_reference"],
        "licence_status": licence_status,
        "is_synthetic": bool(pub["is_synthetic"]),
        "source_references": [
            {
                "source_id": p["source_id"],
                "source_title": p["source_title"],
                "official_url": p["official_url"],
                "source_hash": p["source_hash"],
            }
            for p in provenance
        ],
    }

    if fmt == "JSON":
        out_path = out_dir / f"{publication_id}_v{pub['current_version']}.json"
        payload = {"metadata": metadata_header, "exported_at_utc": now, "records": records}
        content = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
        out_path.write_text(content, encoding="utf-8")
    elif fmt == "JSON-LD":
        out_path = out_dir / f"{publication_id}_v{pub['current_version']}.jsonld"
        payload = {
            "@context": "https://schema.org/",
            "@type": "Dataset",
            "identifier": pub["publication_id"],
            "name": pub["title"],
            "version": pub["current_version"],
            "license": licence_status,
            "isBasedOn": [p["official_url"] or p["document_identifier"] for p in provenance],
            "additionalProperty": metadata_header,
            "hasPart": records,
        }
        content = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
        out_path.write_text(content, encoding="utf-8")
    elif fmt == "CSV":
        out_path = out_dir / f"{publication_id}_v{pub['current_version']}.csv"
        fieldnames = [
            "record_id", "publication_id", "publication_version", "source_id",
            "source_hash", "court_name", "legal_domain", "case_type",
            "judgment_date", "legal_issue", "summary_text", "verification_status", "licence_status"
        ]
        src_hash_map = {p["source_id"]: p["source_hash"] for p in provenance}
        with out_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            for r in records:
                writer.writerow({
                    "record_id": r["record_id"],
                    "publication_id": r["publication_id"],
                    "publication_version": pub["current_version"],
                    "source_id": r["source_id"],
                    "source_hash": src_hash_map.get(r["source_id"], ""),
                    "court_name": r["court_name"] or "",
                    "legal_domain": r["legal_domain"] or "",
                    "case_type": r["case_type"] or "",
                    "judgment_date": r["judgment_date"] or "",
                    "legal_issue": r["legal_issue"] or "",
                    "summary_text": r["summary_text"],
                    "verification_status": r["verification_status"],
                    "licence_status": licence_status,
                })
        content = out_path.read_text(encoding="utf-8")
    elif fmt == "MARKDOWN":
        out_path = out_dir / f"{publication_id}_v{pub['current_version']}.md"
        lines = [
            f"# {pub['title']} (`{pub['publication_id']}` v{pub['current_version']})",
            f"- **Classification**: {pub['data_classification']}",
            f"- **Verification**: {pub['verification_status']}",
            f"- **Methodology**: `{pub['methodology_reference']}`",
            f"- **Licence**: {licence_status}",
            "## Source References",
        ]
        for p in provenance:
            lines.append(f"- `{p['source_id']}`: {p['source_title']} (hash: `{p['source_hash']}`)")
        lines.append("## Records")
        for r in records:
            lines.append(f"- **{r['record_id']}** ({r['court_name'] or 'N/A'}): {r['summary_text']}")
        content = "\n".join(lines) + "\n"
        out_path.write_text(content, encoding="utf-8")
    elif fmt == "RDF_TURTLE":
        out_path = out_dir / f"{publication_id}_v{pub['current_version']}.ttl"
        ttl_lines = [
            "@prefix dcat: <http://www.w3.org/ns/dcat#> .",
            "@prefix dct: <http://purl.org/dc/terms/> .",
            f"<urn:jpais:pub:{pub['publication_id']}> a dcat:Dataset ;",
            f'  dct:title "{pub["title"]}" ;',
            f'  dct:identifier "{pub["publication_id"]}" ;',
            f'  dct:hasVersion "{pub["current_version"]}" ;',
            f'  dct:license "{licence_status}" .',
        ]
        content = "\n".join(ttl_lines) + "\n"
        out_path.write_text(content, encoding="utf-8")
    elif fmt == "PDF":
        out_path = out_dir / f"{publication_id}_v{pub['current_version']}.pdf"
        c = canvas.Canvas(str(out_path), pagesize=A4)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(40, 800, f"JPAIS-IJC Public Export: {pub['publication_id']} (v{pub['current_version']})")
        c.setFont("Helvetica", 10)
        c.drawString(40, 780, f"Title: {pub['title']}")
        c.drawString(40, 765, f"Classification: {pub['data_classification']} | Verification: {pub['verification_status']}")
        c.drawString(40, 750, f"Methodology: {pub['methodology_reference']} | Licence: {licence_status}")
        y = 720
        for p in provenance:
            c.drawString(40, y, f"Source {p['source_id']}: {p['source_title']} ({p['source_hash'][:16]}...)")
            y -= 15
        c.save()
        content = out_path.read_bytes().hex()
    else:
        raise ExportValidationError(f"Unsupported export format: {export_format}")

    sha = compute_sha256_text(content)
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO public_export_records (
                export_id, publication_id, export_format, file_path, sha256_hash, licence_status, exported_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (f"EXP-{uuid.uuid4().hex[:10]}", publication_id, fmt, str(out_path), sha, licence_status, now),
        )
        write_audit_log(
            conn,
            "PUBLIC_EXPORT_GENERATED",
            "public_export",
            publication_id,
            "export_engine",
            {"format": fmt, "sha256": sha},
        )
    return out_path
