# Kamus Data Graf Pengetahuan Hukum / Legal Knowledge Graph Dictionary

- **Bahasa Utama**: Bahasa Indonesia (dengan padanan teknis Bahasa Inggris)
- **Prinsip Netralitas**: Jumlah sitasi atau sentralitas graf **tidak** menunjukkan otoritas hukum atau kualitas hakim, dan sitasi antarputusan **tidak** otomatis berarti preseden mengikat.

## Entitas (`node_type`)
`Judgment`, `Court`, `LegalDomain`, `CaseType`, `LegalIssue`, `LegalProvision`, `LegalConcept`, `LegalPrinciple`, `JudicialFinding`, `JudicialReasoning`, `JudicialOutcome`, `SourcePassage`.

## Relasi (`edge_type`)
- `DECIDED_BY`: Menghubungkan `Judgment` ke `Court`.
- `CITES_PROVISION`: Menghubungkan `Judgment` ke `LegalProvision`.
- `ADDRESSES_ISSUE`: Menghubungkan `Judgment` ke `LegalIssue`.
- `CONSIDERS_CONCEPT`: Menghubungkan `Judgment` ke `LegalConcept`.
- `GROUNDED_IN`: Menghubungkan temuan/anotasi ke `SourcePassage`.
- `CITES_JUDGMENT` vs `REFERS_TO_JUDGMENT`: Membedakan rujukan eksplisit sebagai dasar pertimbangan dari sekadar penyebutan administratif/historis.

## Contoh Sintetis
`(SYN-PUT-2026-0001) -[CITES_PROVISION]-> (Pasal 1243 KUHPerdata) [status: SYNTHETIC]`
