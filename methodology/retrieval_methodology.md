# Sovereign Legal Memory & Retrieval Methodology (`07-sovereign-legal-memory`)

- **Process Types**: `RULE_BASED` (exact statutory/case ID) + `STATISTICAL` / `AI_ASSISTED` (local embeddings)
- **Status**: `PROPOSED_DOCUMENTATION`

## Sovereign Local Retrieval
1. Retrieval operates locally on the Dell Precision 7540 (`127.0.0.1` Qdrant/Neo4j/PostgreSQL + local `bge-m3` / `qwen2.5:3b`) without transmitting confidential data to external commercial APIs.
2. Deterministic statutory hierarchy checks run prior to generative synthesis.
3. Retrieved passages are returned with source identifiers and verification statuses; AI summaries are never presented as official court text.
