# Public Data Flow

1. Upstream component (001–009) or synthetic fixture registers candidate record in `publications` (`DRAFT`).
2. `ProvenanceVerifier` validates source URLs, SHA-256 hashes, and upstream component references (`SOURCE_VALIDATION`).
3. Data quality & schema validation checks required fields (`DATA_QUALITY_REVIEW`).
4. `PrivacyGate` scans for PII, restricted fields, reviewer identities, and neutrality violations (`PRIVACY_REVIEW`).
5. Legal & context review verifies disclaimers, AI disclosure, and limitation statements (`LEGAL_AND_CONTEXT_REVIEW`).
6. Authorised human reviewer records explicit `human_approvals` entry (`HUMAN_APPROVAL` → `APPROVED_FOR_PUBLICATION`).
7. Release manager publishes record (`PUBLISHED`), making it visible to `DashboardDataService` and `ExportEngine`.
8. Public users may submit `correction_reports`; validated issues transition the publication to `NEEDS_CORRECTION`, `SUPERSEDED`, or `WITHDRAWN`.
