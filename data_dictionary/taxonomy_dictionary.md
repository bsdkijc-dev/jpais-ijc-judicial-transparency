# Kamus Data Taksonomi & Klasifikasi / Taxonomy & Classification Dictionary

- **Bahasa Utama**: Bahasa Indonesia (dengan padanan teknis Bahasa Inggris)

## 1. `legal_domain`
- **Definisi Sederhana (ID)**: Bidang hukum utama yang dibahas dalam perkara (misalnya Perdata, Pidana, TUN, Niaga, Hubungan Industrial).
- **Plain-Language Definition (EN)**: Primary area(s) of law addressed in the judgment.
- **Technical Definition**: Multi-label controlled taxonomy term from `04-legal-taxonomy`.
- **Data Type**: `array[string]` (multi-label; satu perkara dapat masuk lebih dari satu kategori).
- **Extraction Method**: `HYBRID` (rule-based statutory cues + AI-assisted suggestion + human review).
- **Known Limitations**: Klasifikasi tidak sama dengan pertimbangan hukum hakim dan tidak menggambarkan keseluruhan isi putusan.
- **Synthetic Example**: `["Hukum Perdata", "Wanprestasi (Sintetis)"]`

## 2. `confidence_score`
- **Definisi Sederhana (ID)**: Nilai perkiraan teknis dari model klasifikasi; bukan tingkat kebenaran hukum.
- **Plain-Language Definition (EN)**: Technical model score indicating statistical fit; not a measure of legal truth.
- **Data Type**: `float (0.0–1.0)` | **Verification Requirements**: Displayed only alongside model version and human verification status.
- **Synthetic Example**: `0.87 (SYNTHETIC_DEMO)`
