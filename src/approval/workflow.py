"""Human approval workflow and AI verification safeguards."""

import sqlite3
import uuid

from src.core.exceptions import PrivacyGateError, PublicationGateError
from src.database.connection import transaction, utc_now_iso, write_audit_log
from src.privacy.gate import EMAIL_RE, PHONE_RE


def record_human_approval(
    conn: sqlite3.Connection,
    publication_id: str,
    reviewer_role_id: str,
    decision: str,
    release_version: str,
    checklist_passed: bool,
    notes: str = "",
) -> str:
    if EMAIL_RE.search(reviewer_role_id) or PHONE_RE.search(reviewer_role_id):
        raise PrivacyGateError("reviewer_role_id must not contain private email or phone details")
    if decision not in {"APPROVED", "REJECTED", "NEEDS_CORRECTION"}:
        raise PublicationGateError(f"Invalid approval decision: {decision}")
    if decision == "APPROVED" and not checklist_passed:
        raise PublicationGateError("Cannot record APPROVED when checklist_passed is False")

    approval_id = f"APP-{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO human_approvals (
                approval_id, publication_id, reviewer_role_id, decision,
                release_version, checklist_passed, notes, approval_date_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (approval_id, publication_id, reviewer_role_id, decision, release_version, 1 if checklist_passed else 0, notes, now),
        )
        write_audit_log(
            conn,
            "HUMAN_APPROVAL_RECORDED",
            "human_approval",
            approval_id,
            reviewer_role_id,
            {"publication_id": publication_id, "decision": decision, "version": release_version},
        )
    return approval_id
