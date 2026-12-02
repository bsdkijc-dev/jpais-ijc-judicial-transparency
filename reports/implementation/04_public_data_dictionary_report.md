# Public Data Dictionary Register

- **Generated (UTC)**: 2026-12-02T06:42:32Z

> **Epistemic Tag Legend**:
> - `VERIFIED_FACT`: Directly observed in SQLite/files during this run.
> - `SYSTEM_GENERATED`: Produced automatically by `09-judicial-transparency` scripts.
> - `HUMAN_REVIEWED`: Backed by a `human_approvals` record.
> - `SYNTHETIC_EXAMPLE`: Synthetic demonstration data only (not real court records).
> - `PROPOSED_POLICY`: Governance draft awaiting human institutional sign-off.
> - `UNRESOLVED_ISSUE`: Upstream dependency or open item requiring action.

- **Tag**: `PROPOSED_POLICY` / `SYNTHETIC_EXAMPLE`
- **Fields Documented**: 3

- `annotation_category` (enum): Pengelompokan bagian putusan: dalil, fakta, pertimbangan hakim, amar, atau saran AI.
- `document_identifier` (string): Nomor atau kode unik putusan pengadilan.
- `judgment_date` (date): Tanggal putusan diucapkan oleh majelis hakim.
