# Publication Lifecycle State Machine

## Primary Progression
`DRAFT` → `SOURCE_VALIDATION` → `DATA_QUALITY_REVIEW` → `PRIVACY_REVIEW` → `LEGAL_AND_CONTEXT_REVIEW` → `HUMAN_APPROVAL` → `APPROVED_FOR_PUBLICATION` → `PUBLISHED` → `PERIODIC_REVIEW`

## Exception & Terminal Transitions
- Any review stage → `NEEDS_CORRECTION` or `REJECTED`
- `NEEDS_CORRECTION` → `DRAFT` or `SOURCE_VALIDATION`
- `PUBLISHED` / `PERIODIC_REVIEW` → `SUSPENDED`, `SUPERSEDED`, or `WITHDRAWN`
- `SUSPENDED` → `PERIODIC_REVIEW` or `WITHDRAWN`

## Hard Invariants
- Cannot reach `APPROVED_FOR_PUBLICATION` or `PUBLISHED` without a valid `human_approvals` row (`decision = 'APPROVED'`).
- Cannot reach `PUBLISHED` if `privacy_assessments` failed or `data_classification = 'RESTRICTED'`.
