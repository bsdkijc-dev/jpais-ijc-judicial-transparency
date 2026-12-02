# Metadata Extraction Methodology (`02-judgment-metadata`)

- **Process Types**: `RULE_BASED` + `HUMAN_VERIFIED`
- **Status**: `PROPOSED_DOCUMENTATION`

## Extraction & Normalisation
1. Header fields (`document_identifier`, `court_name`, `judgment_date`) are parsed deterministically using regex and court-registry normalisation tables.
2. **Zero-Imputation Rule**: Missing dates or fields remain `NULL` / empty with completeness flags; values are never guessed or imputed.
3. Personal identifiers (NIK, addresses, phone numbers) are excluded before metadata enters public tables.
