"""Correction and public feedback workflow manager."""

import sqlite3
import uuid
from typing import Optional

from src.core.exceptions import CorrectionWorkflowError, PrivacyGateError
from src.database.connection import transaction, utc_now_iso, write_audit_log
from src.privacy.gate import EMAIL_RE, PHONE_RE


CORRECTION_TRANSITIONS = {
    "RECEIVED": {"UNDER_REVIEW"},
    "UNDER_REVIEW": {"NEEDS_MORE_INFORMATION", "VALIDATED", "NOT_SUBSTANTIATED"},
    "NEEDS_MORE_INFORMATION": {"UNDER_REVIEW", "CLOSED"},
    "VALIDATED": {"CORRECTION_REQUIRED"},
    "CORRECTION_REQUIRED": {"CORRECTED"},
    "CORRECTED": {"CLOSED"},
    "NOT_SUBSTANTIATED": {"CLOSED"},
    "CLOSED": set(),
}


def submit_correction_report(
    conn: sqlite3.Connection,
    publication_id: str,
    issue_category: str,
    description: str,
    source_reference: Optional[str] = None,
    version_affected: Optional[str] = None,
) -> str:
    if EMAIL_RE.search(description) or PHONE_RE.search(description):
        raise PrivacyGateError("Correction description must not contain personal email or phone numbers")
    pub = conn.execute("SELECT publication_id FROM publications WHERE publication_id = ?", (publication_id,)).fetchone()
    if not pub:
        raise CorrectionWorkflowError(f"Unknown publication_id: {publication_id}")

    feedback_id = f"FB-{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO correction_reports (
                feedback_id, publication_id, issue_category, description,
                source_reference, review_status, version_affected, submission_date_utc
            ) VALUES (?, ?, ?, ?, ?, 'RECEIVED', ?, ?)
            """,
            (feedback_id, publication_id, issue_category, description, source_reference, version_affected, now),
        )
        write_audit_log(
            conn,
            "CORRECTION_REPORT_SUBMITTED",
            "correction_report",
            feedback_id,
            "public_submitter",
            {"publication_id": publication_id, "issue_category": issue_category},
        )
    return feedback_id


def transition_correction_status(
    conn: sqlite3.Connection,
    feedback_id: str,
    target_status: str,
    actor_role_id: str,
    action_notes: str,
) -> str:
    row = conn.execute("SELECT * FROM correction_reports WHERE feedback_id = ?", (feedback_id,)).fetchone()
    if not row:
        raise CorrectionWorkflowError(f"Correction report not found: {feedback_id}")

    current = row["review_status"]
    if target_status not in CORRECTION_TRANSITIONS.get(current, set()):
        raise CorrectionWorkflowError(f"Invalid correction transition: {current} -> {target_status}")

    now = utc_now_iso()
    res_date = now if target_status in {"CORRECTED", "CLOSED", "NOT_SUBSTANTIATED"} else row["resolution_date_utc"]
    with transaction(conn):
        conn.execute(
            """
            UPDATE correction_reports
            SET review_status = ?, action_taken = ?, resolution_date_utc = ?
            WHERE feedback_id = ?
            """,
            (target_status, action_notes, res_date, feedback_id),
        )
        conn.execute(
            """
            INSERT INTO correction_actions (
                action_id, feedback_id, actor_role_id, from_status, to_status, action_notes, action_date_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (f"ACT-{uuid.uuid4().hex[:10]}", feedback_id, actor_role_id, current, target_status, action_notes, now),
        )
        write_audit_log(
            conn,
            "CORRECTION_STATUS_CHANGED",
            "correction_report",
            feedback_id,
            actor_role_id,
            {"from": current, "to": target_status},
        )
    return target_status
