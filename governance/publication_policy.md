# Publication Governance Policy (Proposed)

- **Status**: `PROPOSED`

## Controlled Lifecycle States
`DRAFT` → `SOURCE_VALIDATION` → `DATA_QUALITY_REVIEW` → `PRIVACY_REVIEW` → `LEGAL_AND_CONTEXT_REVIEW` → `HUMAN_APPROVAL` → `APPROVED_FOR_PUBLICATION` → `PUBLISHED` → `PERIODIC_REVIEW`

Exception / terminal states:
- `NEEDS_CORRECTION`
- `REJECTED`
- `SUSPENDED`
- `SUPERSEDED`
- `WITHDRAWN`

## Mandatory Gate Rules
1. No record may enter `APPROVED_FOR_PUBLICATION` or `PUBLISHED` without passing `SOURCE_VALIDATION`, `DATA_QUALITY_REVIEW`, `PRIVACY_REVIEW`, `LEGAL_AND_CONTEXT_REVIEW`, and an explicit `HUMAN_APPROVAL` record.
2. Only an authorised human reviewer (recorded via an approved reviewer role/identifier—never private personal contact details) may grant `HUMAN_APPROVAL`.
3. Automated scripts must never push data to GitHub, Kaggle, or any public website without explicit human authorisation.
4. Every state transition is logged in `publication_events` and `audit_logs` with UTC timestamps.
