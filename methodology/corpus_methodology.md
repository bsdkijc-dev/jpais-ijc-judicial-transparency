# Corpus Collection Methodology (`01-public-judgment-corpus`)

- **Process Types**: `MANUAL` + `RULE_BASED` (respecting source WAF/access controls)
- **Status**: `PROPOSED_DOCUMENTATION` (awaiting Dell Precision 7540 Agent 002 audit)

## Collection & Privacy Controls
1. Documents are sourced strictly from verified public court portals (e.g., *Direktori Putusan Mahkamah Agung RI* or Constitutional Court *MKRI*) or formal data-access channels.
2. Automated collection halts on HTTP 403/WAF challenges; access controls are never bypassed.
3. Each document receives a SHA-256 `source_hash`, `retrieval_date_utc`, and `source_type` (`OFFICIAL` / `SECONDARY`).
4. Restricted/confidential decisions (e.g., juvenile cases, closed proceedings) are excluded prior to public indexing.
