# Changelog

All notable changes to `09-judicial-transparency` are documented in this file.

## [0.1.0] - 2026-12-02
### Added
- Initial MVP architecture, governance policies (transparency, publication, public information, privacy, correction, accessibility), and JSON schemas.
- 21-table SQLite schema (`database/schema.sql`) with primary keys, foreign keys, unique constraints, indexes, and UTC timestamps.
- Core Python modules (`src/core`, `src/database`, `src/catalogue`, `src/provenance`, `src/publication`, `src/privacy`, `src/approval`, `src/correction`, `src/exports`, `src/dashboard`, `src/cli`).
- Bilingual (Indonesian primary, English secondary) Data Dictionary and Methodology Portal covering Agents 001–009.
- Synthetic benchmark/fixture datasets and manifests (`datasets/synthetic/`).
- Local Streamlit dashboard (`dashboard/app.py`) bound to approved public records only.
- CLI & automation scripts (`scripts/`).
- 55+ automated tests across unit, integration, privacy, and publication suites.
- Initial repository audit, readiness assessment, and 13 transparency reports (`reports/`).
