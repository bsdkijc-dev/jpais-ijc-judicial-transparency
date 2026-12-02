# Legal Annotation Methodology (`03-legal-annotation`)

- **Process Types**: `MANUAL` + `AI_ASSISTED` (strictly separated)
- **Status**: `PROPOSED_DOCUMENTATION`

## Safeguards
1. Every annotation is tagged with `annotation_category` (e.g., `PARTY_ALLEGATION` vs `COURT_ESTABLISHED_FACT` vs `JUDICIAL_REASONING`), `source_passage`, `guideline_version`, and `verification_status`.
2. AI-generated suggestions carry `AI_SUGGESTED` status and **cannot** be promoted to `HUMAN_VERIFIED` without a recorded human review in `human_approvals`.
3. Private reviewer identities and internal working notes are never exposed publicly.
