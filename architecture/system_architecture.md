# System Architecture — 09-judicial-transparency

## Architectural Layers
1. **Upstream Ingestion & Provenance Adapter (`src/provenance/`)**: Validates source references, SHA-256 hashes, and verification statuses from Agents 001–009 without duplicating raw judgment documents.
2. **Privacy & Neutrality Gate (`src/privacy/`)**: Screens metadata, annotations, and narrative text for PII, minor/vulnerable-person identifiers, restricted fields, private reviewer identities, and prohibited judicial-ranking language.
3. **Publication & Approval Engine (`src/publication/`, `src/approval/`)**: Enforces the 9-stage publication lifecycle, blocks unapproved releases, and records human approval metadata.
4. **SQLite Transparency Registry (`database/schema.sql`, `src/database/`)**: 21-table ACID-compliant relational store with foreign keys, unique constraints, indexes, version history, and audit logs.
5. **Public Catalogue, Corrections & Exports (`src/catalogue/`, `src/correction/`, `src/exports/`)**: Manages public information products, correction/withdrawal workflows, and provenance-preserving CSV/JSON/JSON-LD/Markdown/PDF/RDF exports.
6. **Local Explorer & CLI (`src/dashboard/`, `dashboard/app.py`, `src/cli/`)**: Read-only Streamlit prototype bound to `127.0.0.1` displaying strictly `PUBLISHED` / `APPROVED_FOR_PUBLICATION` records.
