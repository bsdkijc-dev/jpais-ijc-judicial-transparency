# Kamus Data Anotasi Hukum / Legal Annotation Dictionary

- **Bahasa Utama**: Bahasa Indonesia (dengan padanan teknis Bahasa Inggris)
- **Prinsip Kunci**: Membedakan secara tegas antara dalil para pihak, fakta persidangan, pertimbangan hukum hakim, amar putusan, dan saran AI.

## Kategori Anotasi (`annotation_category`)
- **Definisi Sederhana (ID)**: Pengelompokan bagian-bagian dalam teks putusan agar pembaca tahu mana klaim pihak, fakta hukum, pertimbangan hakim, dan putusan akhir.
- **Plain-Language Definition (EN)**: Structural classification of judgment passages separating party claims, established facts, judicial reasoning, disposition, and AI suggestions.
- **Data Type**: `enum`
- **Allowed Values**:
  - `PARTY_ALLEGATION` (Dalil Penggugat/Pemohon/Penuntut)
  - `PARTY_ARGUMENT` (Argumentasi Para Pihak)
  - `EVIDENCE` (Alat Bukti)
  - `COURT_ESTABLISHED_FACT` (Fakta Hukum yang Terbukti)
  - `DISPUTED_FACT` (Fakta yang Dipersengketakan)
  - `LEGAL_ISSUE` (Pokok Permasalahan Hukum)
  - `LEGAL_PROVISION` (Ketentuan Peraturan Perundang-undangan)
  - `JUDICIAL_REASONING` (Pertimbangan Hukum / *Ratio Decidendi*)
  - `JUDICIAL_FINDING` (Temuan Hakim)
  - `JUDICIAL_CONCLUSION` (Kesimpulan Hakim)
  - `DISPOSITION` (Amar Putusan)
  - `ANNOTATOR_INTERPRETATION` (Interpretasi Anotator)
  - `AI_SUGGESTION` (Saran Anotasi Berbasis AI)
- **Verification Requirements**: `AI_SUGGESTION` **wajib** tetap berstatus `AI_SUGGESTED` dan tidak boleh ditampilkan sebagai `HUMAN_VERIFIED` tanpa catatan tinjauan manusia (`human_approvals`).
- **Known Limitations**: Identitas pribadi anotator tidak pernah dipublikasikan; catatan internal anotasi bersifat terbatas.
- **Synthetic Example**: `{"category": "JUDICIAL_REASONING", "verification_status": "SYNTHETIC", "source_passage": "Para. 42 (Sintetis)"}`
