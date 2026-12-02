"""Controlled publication lifecycle state machine and gate enforcement."""

import json
import sqlite3
import uuid
from typing import Any, Dict, List, Optional

from src.core.exceptions import DuplicatePublicationError, PublicationGateError
from src.database.connection import transaction, utc_now_iso, write_audit_log
from src.provenance.resolver import compute_sha256_text, verify_source_reference


ALLOWED_TRANSITIONS = {
    "DRAFT": {"SOURCE_VALIDATION", "NEEDS_CORRECTION", "REJECTED"},
    "SOURCE_VALIDATION": {"DATA_QUALITY_REVIEW", "NEEDS_CORRECTION", "REJECTED"},
    "DATA_QUALITY_REVIEW": {"PRIVACY_REVIEW", "NEEDS_CORRECTION", "REJECTED"},
    "PRIVACY_REVIEW": {"LEGAL_AND_CONTEXT_REVIEW", "NEEDS_CORRECTION", "REJECTED"},
    "LEGAL_AND_CONTEXT_REVIEW": {"HUMAN_APPROVAL", "NEEDS_CORRECTION", "REJECTED"},
    "HUMAN_APPROVAL": {"APPROVED_FOR_PUBLICATION", "NEEDS_CORRECTION", "REJECTED"},
    "APPROVED_FOR_PUBLICATION": {"PUBLISHED", "SUSPENDED", "WITHDRAWN"},
    "PUBLISHED": {"PERIODIC_REVIEW", "NEEDS_CORRECTION", "SUSPENDED", "SUPERSEDED", "WITHDRAWN"},
    "PERIODIC_REVIEW": {"PUBLISHED", "NEEDS_CORRECTION", "SUSPENDED", "SUPERSEDED", "WITHDRAWN"},
    "NEEDS_CORRECTION": {"DRAFT", "SOURCE_VALIDATION", "REJECTED"},
    "SUSPENDED": {"PERIODIC_REVIEW", "WITHDRAWN"},
    "REJECTED": set(),
    "SUPERSEDED": set(),
    "WITHDRAWN": set(),
}


def register_publication(
    conn: sqlite3.Connection,
    publication_id: str,
    title: str,
    description: str,
    category_id: str,
    responsible_component: str,
    data_classification: str,
    verification_status: str,
    methodology_reference: str,
    release_formats: List[str],
    is_synthetic: bool = False,
    version: str = "0.1.0",
    actor_role_id: str = "system_registry",
) -> str:
    existing = conn.execute(
        "SELECT publication_id FROM publications WHERE publication_id = ? OR LOWER(title) = LOWER(?)",
        (publication_id, title),
    ).fetchone()
    if existing:
        raise DuplicatePublicationError(
            f"Duplicate publication detected (id={publication_id} or title='{title}')"
        )

    now = utc_now_iso()
    content_hash = compute_sha256_text(f"{publication_id}|{title}|{description}|{version}")
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO publications (
                publication_id, title, description, category_id, responsible_component,
                data_classification, verification_status, publication_status, current_version,
                methodology_reference, release_formats, is_synthetic, created_at_utc, updated_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?)
            """,
            (
                publication_id,
                title,
                description,
                category_id,
                responsible_component,
                data_classification,
                verification_status,
                version,
                methodology_reference,
                json.dumps(release_formats),
                1 if is_synthetic else 0,
                now,
                now,
            ),
        )
        conn.execute(
            """
            INSERT INTO publication_versions (
                version_id, publication_id, version_number, change_summary, content_hash, created_by_role, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (f"VER-{uuid.uuid4().hex[:10]}", publication_id, version, "Initial draft registration", content_hash, actor_role_id, now),
        )
        conn.execute(
            """
            INSERT INTO publication_events (event_id, publication_id, from_status, to_status, actor_role_id, reason, event_time_utc)
            VALUES (?, ?, NULL, 'DRAFT', ?, 'Initial registration', ?)
            """,
            (f"EVT-{uuid.uuid4().hex[:10]}", publication_id, actor_role_id, now),
        )
        write_audit_log(conn, "PUBLICATION_REGISTERED", "publication", publication_id, actor_role_id, {"version": version})
    return publication_id


def transition_publication_status(
    conn: sqlite3.Connection,
    publication_id: str,
    target_status: str,
    actor_role_id: str,
    reason: str = "",
) -> str:
    pub = conn.execute("SELECT * FROM publications WHERE publication_id = ?", (publication_id,)).fetchone()
    if not pub:
        raise PublicationGateError(f"Publication not found: {publication_id}")

    current = pub["publication_status"]
    if target_status not in ALLOWED_TRANSITIONS.get(current, set()):
        raise PublicationGateError(f"Invalid transition from {current} to {target_status}")

    # Gate checks for publishing or approval
    if target_status in {"APPROVED_FOR_PUBLICATION", "PUBLISHED"}:
        if pub["data_classification"] in {"RESTRICTED", "INTERNAL_RESEARCH"}:
            raise PublicationGateError(
                f"Cannot publish {publication_id} with classification {pub['data_classification']}"
            )
        if not pub["methodology_reference"]:
            raise PublicationGateError(f"Missing methodology_reference for {publication_id}")

        # Must have at least one valid provenance & source reference
        sources = conn.execute(
            """
            SELECT sr.* FROM public_source_references sr
            JOIN provenance_records pr ON sr.source_id = pr.source_id
            WHERE pr.publication_id = ?
            """,
            (publication_id,),
        ).fetchall()
        if not sources:
            raise PublicationGateError(f"Publication {publication_id} has no linked source references")
        for s in sources:
            errs = verify_source_reference(dict(s))
            if errs:
                raise PublicationGateError(f"Source validation failed for {s['source_id']}: {errs}")

        # Must have passed automated privacy assessment
        priv = conn.execute(
            "SELECT * FROM privacy_assessments WHERE publication_id = ? ORDER BY assessed_at_utc DESC LIMIT 1",
            (publication_id,),
        ).fetchone()
        if not priv or priv["automated_scan_passed"] != 1:
            raise PublicationGateError(f"Privacy assessment missing or failed for {publication_id}")

        # Must have valid human approval
        approval = conn.execute(
            """
            SELECT * FROM human_approvals
            WHERE publication_id = ? AND decision = 'APPROVED' AND checklist_passed = 1
            ORDER BY approval_date_utc DESC LIMIT 1
            """,
            (publication_id,),
        ).fetchone()
        if not approval:
            raise PublicationGateError(f"Human approval record required before {target_status}")

        # AI-generated records cannot be marked HUMAN_VERIFIED without human approval
        if pub["verification_status"] == "AI_SUGGESTED":
            raise PublicationGateError("AI_SUGGESTED content cannot be published without human verification status update")

    now = utc_now_iso()
    with transaction(conn):
        if target_status == "PUBLISHED":
            conn.execute(
                "UPDATE publications SET publication_status = ?, publication_date_utc = ?, last_reviewed_utc = ?, updated_at_utc = ? WHERE publication_id = ?",
                (target_status, now, now, now, publication_id),
            )
        else:
            conn.execute(
                "UPDATE publications SET publication_status = ?, updated_at_utc = ? WHERE publication_id = ?",
                (target_status, now, publication_id),
            )
        conn.execute(
            """
            INSERT INTO publication_events (event_id, publication_id, from_status, to_status, actor_role_id, reason, event_time_utc)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (f"EVT-{uuid.uuid4().hex[:10]}", publication_id, current, target_status, actor_role_id, reason, now),
        )
        write_audit_log(
            conn,
            "PUBLICATION_TRANSITION",
            "publication",
            publication_id,
            actor_role_id,
            {"from": current, "to": target_status, "reason": reason},
        )
    return target_status


def withdraw_publication(
    conn: sqlite3.Connection,
    publication_id: str,
    reason: str,
    approved_by_role: str,
    superseded_by_id: Optional[str] = None,
) -> str:
    target = "SUPERSEDED" if superseded_by_id else "WITHDRAWN"
    transition_publication_status(conn, publication_id, target, approved_by_role, reason=reason)
    withdrawal_id = f"WD-{uuid.uuid4().hex[:10]}"
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO withdrawal_records (withdrawal_id, publication_id, reason, superseded_by_id, approved_by_role, withdrawn_at_utc)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (withdrawal_id, publication_id, reason, superseded_by_id, approved_by_role, utc_now_iso()),
        )
        write_audit_log(
            conn,
            "PUBLICATION_WITHDRAWN",
            "publication",
            publication_id,
            approved_by_role,
            {"withdrawal_id": withdrawal_id, "reason": reason, "superseded_by_id": superseded_by_id},
        )
    return withdrawal_id
