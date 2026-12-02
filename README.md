# JPAIS-IJC 09 — Judicial Transparency, Public Information & Accountability

> **Disclaimer**: This is an independent research and technical transparency infrastructure for the Indonesia Judicial Corpus (JPAIS-IJC). It is **not** an official portal or spokesperson of the Supreme Court of Indonesia (*Mahkamah Agung Republik Indonesia*) or any court institution, and does not issue official institutional statements or legal interpretations.

## Overview

`09-judicial-transparency` transforms verified judicial information and human-reviewed analytical outputs from JPAIS-IJC Micro-Agents 001–009 into accessible, traceable, privacy-preserving public information.

### Core Capabilities
- **Public Information Catalogue & Source Explorer**: Searchable registry of approved public records with provenance, SHA-256 source hashes, and verified official URLs.
- **Controlled Publication Lifecycle**: 9-stage publication gate (`DRAFT` → `SOURCE_VALIDATION` → `DATA_QUALITY_REVIEW` → `PRIVACY_REVIEW` → `LEGAL_AND_CONTEXT_REVIEW` → `HUMAN_APPROVAL` → `APPROVED_FOR_PUBLICATION` → `PUBLISHED` → `PERIODIC_REVIEW`) plus `NEEDS_CORRECTION`, `REJECTED`, `SUSPENDED`, `SUPERSEDED`, and `WITHDRAWN`.
- **Privacy by Design**: Automated PII/minor/restricted-field screening (preliminary control only; human review remains mandatory).
- **AI Transparency & Agent 009 Integration**: Explicit disclosure of AI assistance, model/method, human review status, limitations, and separation of synthetic benchmarks vs. human-verified benchmarks.
- **Correction & Withdrawal Register**: Structured public feedback workflow (`RECEIVED` → `UNDER_REVIEW` → `VALIDATED` → `CORRECTION_REQUIRED` → `CORRECTED` → `CLOSED`).
- **Provenance-Preserving Export Engine**: CSV, JSON, JSON-LD, Markdown, PDF, and RDF/Turtle exports embedding dataset ID, version, source references, methodology, and verified licence status.
- **Local Streamlit Dashboard**: Read-only public explorer displaying strictly `PUBLISHED` / `APPROVED_FOR_PUBLICATION` records (unpublished items remain hidden or marked pending).

## Quick Start (Local, Zero-Cost)

```bash
cd jpais-ijc/09-judicial-transparency
bash scripts/setup.sh
source .venv/bin/activate
python scripts/initialise_db.py
pytest -q
streamlit run dashboard/app.py --server.address 127.0.0.1
```

## Important Limitations
- Built and tested in a sandboxed environment with **synthetic fixtures** because upstream directories `00-governance-and-standards/` through `08-ai-evaluation/` and `10-synthetic-test-datasets/` were not present in the build sandbox (see `reports/repository_audit/repository_audit_and_readiness.md`).
- Automated privacy screening is a preliminary filter and never replaces human legal/privacy review.
- No data is published externally (GitHub/Kaggle/web) without explicit human approval.
