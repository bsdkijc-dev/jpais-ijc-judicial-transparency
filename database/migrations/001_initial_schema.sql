PRAGMA foreign_keys = ON;

-- 1. publication_categories
CREATE TABLE IF NOT EXISTS publication_categories (
    category_id TEXT PRIMARY KEY,
    name_id TEXT NOT NULL,
    name_en TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- 2. publications
CREATE TABLE IF NOT EXISTS publications (
    publication_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category_id TEXT NOT NULL,
    responsible_component TEXT NOT NULL,
    data_classification TEXT NOT NULL CHECK (data_classification IN ('PUBLIC_APPROVED', 'PUBLIC_SYNTHETIC', 'INTERNAL_RESEARCH', 'RESTRICTED')),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('UNVERIFIED', 'SYNTHETIC', 'AI_SUGGESTED', 'HUMAN_VERIFIED', 'SOURCE_VERIFIED')),
    publication_status TEXT NOT NULL CHECK (publication_status IN (
        'DRAFT', 'SOURCE_VALIDATION', 'DATA_QUALITY_REVIEW', 'PRIVACY_REVIEW',
        'LEGAL_AND_CONTEXT_REVIEW', 'HUMAN_APPROVAL', 'APPROVED_FOR_PUBLICATION',
        'PUBLISHED', 'PERIODIC_REVIEW', 'NEEDS_CORRECTION', 'REJECTED',
        'SUSPENDED', 'SUPERSEDED', 'WITHDRAWN'
    )),
    current_version TEXT NOT NULL,
    methodology_reference TEXT NOT NULL,
    correction_process TEXT NOT NULL DEFAULT 'correction_reports_register',
    release_formats TEXT NOT NULL, -- JSON array
    is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
    publication_date_utc TEXT,
    last_reviewed_utc TEXT,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (category_id) REFERENCES publication_categories(category_id)
);

-- 3. publication_versions
CREATE TABLE IF NOT EXISTS publication_versions (
    version_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    version_number TEXT NOT NULL,
    change_summary TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    created_by_role TEXT NOT NULL,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (publication_id, version_number),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 4. public_source_references
CREATE TABLE IF NOT EXISTS public_source_references (
    source_id TEXT PRIMARY KEY,
    source_title TEXT NOT NULL,
    issuing_institution TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN ('OFFICIAL', 'SECONDARY', 'SYNTHETIC')),
    official_url TEXT,
    document_identifier TEXT NOT NULL,
    publication_date TEXT,
    judgment_date TEXT,
    source_hash TEXT NOT NULL,
    retrieval_date_utc TEXT NOT NULL,
    verification_status TEXT NOT NULL CHECK (verification_status IN ('UNVERIFIED', 'SYNTHETIC', 'SOURCE_VERIFIED', 'HUMAN_VERIFIED', 'BROKEN_LINK')),
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (document_identifier, source_hash)
);

-- 5. provenance_records
CREATE TABLE IF NOT EXISTS provenance_records (
    provenance_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    upstream_component TEXT NOT NULL,
    extraction_method TEXT NOT NULL CHECK (extraction_method IN ('MANUAL', 'RULE_BASED', 'STATISTICAL', 'AI_ASSISTED', 'HYBRID')),
    transformation_notes TEXT NOT NULL,
    verified_flag INTEGER NOT NULL DEFAULT 0 CHECK (verified_flag IN (0, 1)),
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (publication_id, source_id, upstream_component),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES public_source_references(source_id)
);

-- 6. public_information_records
CREATE TABLE IF NOT EXISTS public_information_records (
    record_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    court_name TEXT,
    court_level TEXT,
    jurisdiction TEXT,
    case_type TEXT,
    legal_domain TEXT,
    judgment_date TEXT,
    procedural_stage TEXT,
    legal_issue TEXT,
    legal_provision TEXT,
    summary_text TEXT NOT NULL,
    data_classification TEXT NOT NULL CHECK (data_classification IN ('PUBLIC_APPROVED', 'PUBLIC_SYNTHETIC', 'INTERNAL_RESEARCH', 'RESTRICTED')),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('UNVERIFIED', 'SYNTHETIC', 'AI_SUGGESTED', 'HUMAN_VERIFIED', 'SOURCE_VERIFIED')),
    is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES public_source_references(source_id)
);

-- 7. public_dataset_registry
CREATE TABLE IF NOT EXISTS public_dataset_registry (
    dataset_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
    licence_status TEXT NOT NULL DEFAULT 'UNSPECIFIED_PENDING_VERIFICATION',
    privacy_status TEXT NOT NULL CHECK (privacy_status IN ('PASSED', 'PENDING', 'FAILED')),
    release_status TEXT NOT NULL,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (publication_id, title),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 8. public_dataset_versions
CREATE TABLE IF NOT EXISTS public_dataset_versions (
    dataset_version_id TEXT PRIMARY KEY,
    dataset_id TEXT NOT NULL,
    version_number TEXT NOT NULL,
    record_count INTEGER NOT NULL CHECK (record_count >= 0),
    sha256_hash TEXT NOT NULL,
    file_path TEXT NOT NULL,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (dataset_id, version_number),
    FOREIGN KEY (dataset_id) REFERENCES public_dataset_registry(dataset_id) ON DELETE CASCADE
);

-- 9. data_dictionary
CREATE TABLE IF NOT EXISTS data_dictionary (
    field_id TEXT PRIMARY KEY,
    domain_group TEXT NOT NULL,
    field_name TEXT NOT NULL UNIQUE,
    plain_definition_id TEXT NOT NULL,
    plain_definition_en TEXT NOT NULL,
    technical_definition TEXT NOT NULL,
    data_type TEXT NOT NULL,
    allowed_values TEXT,
    field_source TEXT NOT NULL,
    extraction_method TEXT NOT NULL,
    normalisation_rules TEXT NOT NULL,
    verification_requirements TEXT NOT NULL,
    known_limitations TEXT NOT NULL,
    synthetic_example TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- 10. methodology_documents
CREATE TABLE IF NOT EXISTS methodology_documents (
    methodology_id TEXT PRIMARY KEY,
    component_name TEXT NOT NULL,
    title TEXT NOT NULL,
    version TEXT NOT NULL,
    process_types TEXT NOT NULL, -- e.g. MANUAL, RULE_BASED, AI_ASSISTED
    document_path TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    publication_status TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (component_name, version)
);

-- 11. ai_transparency_records
CREATE TABLE IF NOT EXISTS ai_transparency_records (
    ai_record_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    ai_task TEXT NOT NULL,
    model_or_method TEXT NOT NULL,
    dataset_scope TEXT NOT NULL,
    human_reviewed INTEGER NOT NULL DEFAULT 0 CHECK (human_reviewed IN (0, 1)),
    verification_status TEXT NOT NULL CHECK (verification_status IN ('AI_SUGGESTED', 'HUMAN_VERIFIED', 'SYNTHETIC', 'UNVERIFIED')),
    known_limitations TEXT NOT NULL,
    disclaimer_text TEXT NOT NULL,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 12. evaluation_publications
CREATE TABLE IF NOT EXISTS evaluation_publications (
    eval_pub_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    framework_version TEXT NOT NULL,
    benchmark_version TEXT NOT NULL,
    benchmark_type TEXT NOT NULL CHECK (benchmark_type IN ('SYNTHETIC', 'HUMAN_VERIFIED_PUBLIC', 'INTERNAL', 'EXPERIMENTAL', 'PRODUCTION')),
    scorecard_domain TEXT NOT NULL CHECK (scorecard_domain IN (
        'metadata_extraction', 'annotation', 'taxonomy_mapping',
        'classification', 'knowledge_graph_integrity', 'retrieval',
        'answer_grounding', 'privacy_and_safety'
    )),
    metrics_json TEXT NOT NULL,
    limitations TEXT NOT NULL,
    failure_modes TEXT NOT NULL,
    human_review_status TEXT NOT NULL,
    evaluation_date_utc TEXT NOT NULL,
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 13. publication_reviews
CREATE TABLE IF NOT EXISTS publication_reviews (
    review_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    review_stage TEXT NOT NULL CHECK (review_stage IN ('SOURCE_VALIDATION', 'DATA_QUALITY_REVIEW', 'PRIVACY_REVIEW', 'LEGAL_AND_CONTEXT_REVIEW', 'PERIODIC_REVIEW')),
    reviewer_role_id TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('PASSED', 'FAILED', 'NEEDS_CORRECTION')),
    checklist_json TEXT NOT NULL,
    notes TEXT,
    reviewed_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 14. privacy_assessments
CREATE TABLE IF NOT EXISTS privacy_assessments (
    assessment_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    automated_scan_passed INTEGER NOT NULL CHECK (automated_scan_passed IN (0, 1)),
    human_review_passed INTEGER NOT NULL DEFAULT 0 CHECK (human_review_passed IN (0, 1)),
    findings_json TEXT NOT NULL,
    assessor_role_id TEXT NOT NULL,
    assessed_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 15. human_approvals
CREATE TABLE IF NOT EXISTS human_approvals (
    approval_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    reviewer_role_id TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('APPROVED', 'REJECTED', 'NEEDS_CORRECTION')),
    release_version TEXT NOT NULL,
    checklist_passed INTEGER NOT NULL CHECK (checklist_passed IN (0, 1)),
    notes TEXT,
    approval_date_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 16. publication_events
CREATE TABLE IF NOT EXISTS publication_events (
    event_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    from_status TEXT,
    to_status TEXT NOT NULL,
    actor_role_id TEXT NOT NULL,
    reason TEXT,
    event_time_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 17. correction_reports
CREATE TABLE IF NOT EXISTS correction_reports (
    feedback_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    issue_category TEXT NOT NULL CHECK (issue_category IN (
        'incorrect_metadata', 'broken_source_link', 'incorrect_taxonomy',
        'annotation_error', 'misleading_summary', 'privacy_concern',
        'duplicate_record', 'outdated_information', 'incorrect_methodology'
    )),
    description TEXT NOT NULL,
    source_reference TEXT,
    review_status TEXT NOT NULL CHECK (review_status IN (
        'RECEIVED', 'UNDER_REVIEW', 'NEEDS_MORE_INFORMATION', 'VALIDATED',
        'CORRECTION_REQUIRED', 'CORRECTED', 'NOT_SUBSTANTIATED', 'CLOSED'
    )),
    action_taken TEXT,
    version_affected TEXT,
    submission_date_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    resolution_date_utc TEXT,
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 18. correction_actions
CREATE TABLE IF NOT EXISTS correction_actions (
    action_id TEXT PRIMARY KEY,
    feedback_id TEXT NOT NULL,
    actor_role_id TEXT NOT NULL,
    from_status TEXT NOT NULL,
    to_status TEXT NOT NULL,
    action_notes TEXT NOT NULL,
    action_date_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (feedback_id) REFERENCES correction_reports(feedback_id) ON DELETE CASCADE
);

-- 19. withdrawal_records
CREATE TABLE IF NOT EXISTS withdrawal_records (
    withdrawal_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    superseded_by_id TEXT,
    approved_by_role TEXT NOT NULL,
    withdrawn_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 20. public_export_records
CREATE TABLE IF NOT EXISTS public_export_records (
    export_id TEXT PRIMARY KEY,
    publication_id TEXT NOT NULL,
    export_format TEXT NOT NULL CHECK (export_format IN ('CSV', 'JSON', 'JSON-LD', 'MARKDOWN', 'PDF', 'RDF_TURTLE')),
    file_path TEXT NOT NULL,
    sha256_hash TEXT NOT NULL,
    licence_status TEXT NOT NULL,
    exported_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    FOREIGN KEY (publication_id) REFERENCES publications(publication_id) ON DELETE CASCADE
);

-- 21. audit_logs
CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    actor_role_id TEXT NOT NULL,
    details_json TEXT NOT NULL,
    created_at_utc TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Indexes for query performance
CREATE INDEX IF NOT EXISTS idx_publications_status ON publications(publication_status);
CREATE INDEX IF NOT EXISTS idx_publications_classification ON publications(data_classification);
CREATE INDEX IF NOT EXISTS idx_public_info_pub ON public_information_records(publication_id);
CREATE INDEX IF NOT EXISTS idx_public_info_court ON public_information_records(court_name, legal_domain);
CREATE INDEX IF NOT EXISTS idx_provenance_pub ON provenance_records(publication_id);
CREATE INDEX IF NOT EXISTS idx_correction_pub_status ON correction_reports(publication_id, review_status);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_logs(entity_type, entity_id);
