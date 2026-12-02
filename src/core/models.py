"""Pydantic data models for JPAIS-IJC Judicial Transparency (compatible with Pydantic v1 & v2)."""

from typing import List, Optional
from pydantic import BaseModel, Field


class SourceReferenceModel(BaseModel):
    source_id: str
    source_title: str
    issuing_institution: str
    source_type: str  # OFFICIAL, SECONDARY, SYNTHETIC
    official_url: Optional[str] = None
    document_identifier: str
    publication_date: Optional[str] = None
    judgment_date: Optional[str] = None
    source_hash: str = Field(..., min_length=64, max_length=64)
    retrieval_date_utc: str
    verification_status: str  # UNVERIFIED, SYNTHETIC, SOURCE_VERIFIED, HUMAN_VERIFIED, BROKEN_LINK


class PublicationModel(BaseModel):
    publication_id: str
    title: str
    description: str
    category_id: str
    responsible_component: str
    data_classification: str  # PUBLIC_APPROVED, PUBLIC_SYNTHETIC, INTERNAL_RESEARCH, RESTRICTED
    verification_status: str  # UNVERIFIED, SYNTHETIC, AI_SUGGESTED, HUMAN_VERIFIED, SOURCE_VERIFIED
    publication_status: str = "DRAFT"
    current_version: str = "0.1.0"
    methodology_reference: str
    correction_process: str = "correction_reports_register"
    release_formats: List[str] = Field(default_factory=lambda: ["JSON"])
    is_synthetic: bool = False


class HumanApprovalModel(BaseModel):
    approval_id: str
    publication_id: str
    reviewer_role_id: str
    decision: str  # APPROVED, REJECTED, NEEDS_CORRECTION
    release_version: str
    checklist_passed: bool
    notes: Optional[str] = None


class CorrectionReportModel(BaseModel):
    feedback_id: str
    publication_id: str
    issue_category: str
    description: str
    source_reference: Optional[str] = None
    review_status: str = "RECEIVED"
    version_affected: Optional[str] = None
