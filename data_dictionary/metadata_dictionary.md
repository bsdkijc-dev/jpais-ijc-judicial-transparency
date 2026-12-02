# Kamus Data Metadata Putusan / Judgment Metadata Dictionary

- **Bahasa Utama**: Bahasa Indonesia (dengan padanan teknis Bahasa Inggris)
- **Status**: `PROPOSED_TEMPLATE` (contoh menggunakan data sintetis `SYNTHETIC`)

## 1. `document_identifier`
- **Definisi Sederhana (ID)**: Nomor atau kode unik putusan pengadilan untuk mengenali berkas perkara secara tepat.
- **Plain-Language Definition (EN)**: Unique court decision number or identifier used to trace a specific judgment file.
- **Technical Definition**: Canonicalised string identifier assigned by the issuing court or corpus registry.
- **Data Type**: `string` | **Allowed Values**: Non-empty alphanumeric/slash/hyphen pattern.
- **Source**: `01-public-judgment-corpus` / `02-judgment-metadata`
- **Extraction Method**: `RULE_BASED` (regex header parsing) + `HUMAN_VERIFIED` check.
- **Normalisation Rules**: Trim whitespace; uppercase court prefix; preserve slash separators.
- **Verification Requirements**: Must match official source header (`SOURCE_VERIFIED`).
- **Known Limitations**: OCR noise on scanned legacy PDFs may alter digits (`0` vs `O`).
- **Synthetic Example**: `"SYN-PUT-2026-0001/Pdt.G/PN.Jkt.Pst"`

## 2. `judgment_date`
- **Definisi Sederhana (ID)**: Tanggal putusan diucapkan oleh majelis hakim.
- **Plain-Language Definition (EN)**: Date on which the judgment was pronounced by the judicial panel.
- **Technical Definition**: ISO-8601 calendar date (`YYYY-MM-DD`) of decision pronouncement.
- **Data Type**: `date (ISO-8601)` | **Allowed Values**: `YYYY-MM-DD` or `NULL` (zero-imputation).
- **Source**: `02-judgment-metadata`
- **Extraction Method**: `RULE_BASED` Indonesian month-name parser.
- **Normalisation Rules**: Convert Indonesian month names (*Januari*–*Desember*) to `YYYY-MM-DD`.
- **Verification Requirements**: Cross-checked against official court docket metadata.
- **Known Limitations**: Missing pronouncement dates are kept `NULL` (never imputed).
- **Synthetic Example**: `"2026-05-14"`

## 3. `court_name` & `court_level`
- **Definisi Sederhana (ID)**: Nama pengadilan dan tingkat peradilan (Pertama, Banding, Kasasi/PK).
- **Plain-Language Definition (EN)**: Name of the court and its judicial tier (First Instance, Appellate, Supreme Court).
- **Technical Definition**: Controlled institutional name mapped to the national court registry.
- **Data Type**: `string` | **Allowed Values**: `FIRST_INSTANCE`, `APPELLATE`, `SUPREME_COURT`, `CONSTITUTIONAL_COURT`.
- **Source**: `02-judgment-metadata`
- **Extraction Method**: `RULE_BASED` lookup against official court registry.
- **Normalisation Rules**: Standardise abbreviations (`PN`, `PT`, `MA RI`, `MK RI`).
- **Verification Requirements**: Must match an active or historical court in the registry.
- **Known Limitations**: Specialised courts (Tipikor, PHI, Niaga) require explicit chamber tagging.
- **Synthetic Example**: `"PN Jakarta Pusat (Sintetis)"` / `"FIRST_INSTANCE"`
