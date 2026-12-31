# Catatan Pembersihan

> Setiap keputusan pembersihan dicatat: masalah, jumlah baris terdampak,
> keputusan, alasan. Format mengikuti PRD §4.1.
>
> Status: **Snapshot final 2026-12-30** — 24.919 posting, 9.057 perusahaan,
> 21.255 unik (3.664 duplikat ditandai), `Other / Unknown` 4.356 (17,48%),
> 5 sumber non-manual. Data manual sudah dihapus dari dataset bersih (CL-016).
>
> **Catatan historis:** CL-001–CL-015 mendokumentasikan tahap sebelumnya,
> termasuk eksperimen data manual (CL-014, CL-015) yang kemudian dihapus.
> Angka final dan cara reproduksinya ada di CL-016 dan CL-017.

---

## CL-001 — Redaksi data pribadi pada deskripsi

- **Masalah:** deskripsi lowongan dapat memuat email dan nomor telepon recruiter.
- **Tindakan:** pada lapisan normalisasi (`scraper/text.py`), email diganti
  `[REDACTED_EMAIL]` dan nomor telepon diganti `[REDACTED_PHONE]`.
- **Cakupan:** seluruh baris yang lolos filter peran (1.077 baris; 1.029 unik).
- **Hasil:** **9 email** dan **12 telepon** teredaksi (akumulasi 10 run). Scan ulang
  `description_text` dengan regex email/telepon = **0 temuan**.
- **Alasan:** PRD §3.1 butir 4 dan §10.5 (data pribadi tidak disimpan/dikirim).
- **Catatan:** payload mentah tetap apa adanya untuk audit, disimpan lokal dan
  tidak di-commit.

---

## CL-002 — Normalisasi periode gaji

- **Masalah:** portal memakai label berbeda (`annual` vs `yearly`) dan mengisi
  `salaryPeriod`/`salary_period` meskipun nilai gaji kosong.
- **Tindakan:** `normalize_salary_period()` di `load.py` memetakan
  `annual/annually/per year/year` → `yearly`, `month/monthly/per month` →
  `monthly`, `hour/hourly` → `hourly`, `day/daily` → `daily`. Periode
  dikosongkan bila `salary_min` dan `salary_max` sama-sama NULL.
- **Hasil:** 288 `yearly`, 12 `monthly`, 729 NULL (tanpa gaji). Sebelum
  normalisasi: `annual` 267 + `yearly` 21 + `monthly` 12.
- **Alasan:** perbandingan gaji antar-portal tidak valid bila label periode
  bercampur. Nilai mentah tetap tersimpan di `data/interim`.

---

## CL-003 — Mata uang gaji

- **Masalah:** gaji muncul dalam banyak mata uang.
- **Keputusan:** D-005 — tidak dijumlahkan lintas mata uang; analisis memakai
  **median per mata uang**; `salary_usd_est` hanya pelengkap dengan kurs bertanggal.
- **Hasil profiling:** 300 lowongan bergaji (29,2%). Sebaran: USD 255, EUR 14,
  CAD 11, GBP 10, INR 6, PHP 1, PLN 1, MXN 1, ZAR 1. Cakupan per sumber: Jobicy
  63,6%, Himalayas 33,6%, Arbeitnow 0%, RemoteOK 0%.
- **Status:** keputusan analisis final; kurs menunggu Hari 5 (O-007).

---

## CL-004 — Pemetaan industri

- **Masalah:** tidak ada portal yang menyediakan **industri perusahaan**; Jobicy
  `jobIndustry` dan Himalayas `categories` adalah kategori pekerjaan (D-017).
- **Rencana:** 4 lapis (portal → kamus perusahaan → aturan kata kunci → ML/Unknown),
  dengan `industry_source` dan `industry_confidence` per baris.
- **Kondisi awal:** 727/727 perusahaan berstatus `unknown`; view analisis
  mengembalikan seluruh 1.029 baris sebagai `Other / Unknown` (LEFT JOIN, bukan
  hilang).
- **Ambang:** `Unknown` <15%; jika >25% → taksonomi disederhanakan (D-003).
- **Status:** belum dijalankan — pekerjaan utama Hari 3 (O-005).

---

## CL-005 — Duplikasi lintas portal

- **Masalah:** lowongan yang sama muncul di beberapa sumber.
- **Keputusan:** D-004/D-020 — jangan hapus; isi `dedup_group_id` + `is_duplicate`;
  validasi manual 50 pasang; sensitivity analysis ambang 85/90/95.
- **Hasil sementara (pencocokan persis company + title):**
  - 82 baris berada dalam grup berisi >1 baris;
  - 31 grup duplikat, **7 grup lintas portal**, 7 baris berlebih;
  - contoh: Monzo (Arbeitnow + Jobicy), CookUnity, Elevenlabs.
- **Interpretasi:** 7 adalah **batas bawah**; judul yang sedikit berbeda belum
  tertangkap. Fuzzy matching dijadwalkan Hari 3–4.
- **Status:** flagging belum diisi di MySQL (`is_duplicate` masih FALSE).

---

## CL-006 — Tanggal relatif

- **Masalah:** sebagian portal dapat menampilkan tanggal relatif.
- **Hasil:** keempat sumber terpakai menyediakan tanggal absolut
  (`created_at`, `date`, `pubDate`) → **tidak ada konversi yang diperlukan**.
- **Status:** ditutup. `posted_date` terisi 100% pada 1.029 baris.

---

## CL-007 — Penggabungan duplikat portal saat load

- **Masalah:** query Himalayas berulang dan snapshot Arbeitnow berulang menghasilkan
  baris dengan `record_id` identik.
- **Tindakan:** `load.py` menyimpan satu baris per `record_id`
  (`(source, source_job_id)`), memilih versi terbaru.
- **Hasil:** 1.077 baris → **1.029 unik** (48 baris digabung). Raw & interim tetap
  utuh; tidak ada data yang dihapus dari sumber.
- **Catatan:** ini berbeda dari dedup **lintas portal** (CL-005) yang memakai
  penandaan, bukan penggabungan.

---

## CL-008 — Lowongan lebih tua dari 30 hari

- **Masalah:** 127 baris (12,3%) bertanggal lebih tua dari 30 hari relatif terhadap
  `max(posted_date)`; seluruhnya dari Himalayas karena pencarian mengembalikan
  lowongan lama.
- **Keputusan sementara:** **pertahankan** dan laporkan dua cakupan — "semua
  lowongan" dan "14 hari terakhir" — daripada membuang diam-diam.
- **Status:** menunggu keputusan Hari 3 (O-008); belum ada kolom flag di MySQL.

---

## CL-009 — Normalisasi nama perusahaan

- **Masalah:** nama perusahaan bervariasi (suffix legal, tanda baca, aksen).
- **Tindakan:** `normalize_company()` menghapus suffix (`Inc`, `Ltd`, `GmbH`, …),
  tanda baca, dan aksen; `dim_company.company_name_normalized` unik.
- **Hasil:** 728 nama tampilan → **727** perusahaan unik (1 tabrakan nama wajar).
- **Status:** selesai untuk level perusahaan; belum memengaruhi industri.

---

## CL-010 — Pemetaan industri perusahaan (Hari 3)

- **Masalah:** tidak satu pun portal menyediakan industri perusahaan (D-017);
  728 perusahaan harus dipetakan ke 14 kategori taksonomi.
- **Tindakan:** 4 lapis berurutan — (1) override manual
  `mapping/company_overrides.csv`, (2) aturan nama perusahaan presisi tinggi,
  (3) skor kata kunci pada 800 karakter pertama deskripsi (bobot 2) dan sisa
  deskripsi (bobot 1), (4) `Other / Unknown`.
- **Normalisasi:** tag HTML dibuang, aksen diseragamkan, pencocokan memakai
  *stem* + akhiran (bank → banking, entertain → entertainment).
- **Agregasi:** industri ditetapkan **per perusahaan** (skor dijumlahkan lintas
  posting), bukan per posting, karena `dim_company.industry_id` hanya satu.
- **Hasil:** 1.029 posting → 728 perusahaan. `Unknown` **113 posting (11,0%)**,
  88 perusahaan (12,1%). Sumber label: override 547, aturan 322, nama 47,
  unknown 113.
- **Validasi:** 50 perusahaan sampel acak berstrata → precision **84%**
  (override 100%, nama perusahaan 90%, aturan teks 72%). Kelemahan utama lapisan
  aturan adalah perusahaan jasa TI/konsultan yang teksnya mirip Technology.
- **Status:** selesai. Gerbang 3 `Unknown` < 15% **LULUS**.

---

## CL-011 — Parsing lokasi (Hari 3)

- **Masalah:** 192 string lokasi mentah, termasuk daftar puluhan negara,
  nama kota, "Worldwide", "Remote", dan string kosong.
- **Tindakan:** kamus 164 negara (nama + alias) dan 90 kota; pencocokan kota
  lebih dulu, lalu negara; daftar multi-negara dipisah sebelum normalisasi.
- **Hasil:** 92 baris multi-negara → `country = "Multiple countries"`,
  `region_group = "Global"` bila lintas benua; 15 lokasi kosong →
  `country = "Unknown"`; hanya **7 baris (0,7%)** benar-benar tak dikenali.
- **Distribusi:** North America 492, Europe 307, Latin America 83,
  South Asia 54, Southeast Asia 38, Sub-Saharan Africa 19, Middle East 11.
- **Status:** selesai.

---

## CL-012 — Deduplikasi lintas portal (Hari 3)

- **Tindakan:** kunci eksak `company + title` (D-020) digabung dengan fuzzy
  `token_sort_ratio` (bobot perusahaan 40%, judul 60%), jendela ±14 hari.
- **Guard (menekan false positive):** level senioritas portal berbeda, kata
  level pada judul berbeda (Senior vs Lead vs Staff), atau nomor requisition
  berbeda → bukan duplikat.
- **Hasil ambang 90:** 109 pasangan, **70 baris duplikat (6,8%)**, 47 grup.
- **Sensitivitas:** 85 → 93 duplikat; 90 → 70; 95 → 54.
- **Validasi:** 50 pasangan acak (25 eksak + 25 fuzzy) → precision **96%**
  (2 false positive: beda level Senior vs Lead, dan beda teknologi Databricks
  vs AWS).
- **Status:** selesai. Baris **tidak dihapus**; `dedup_group_id` dan
  `is_duplicate` disimpan. 959 lowongan unik dipakai untuk analisis.

---

## CL-013 — Snapshot bersih (Hari 3)

- **Keluaran:** `data/clean/postings.parquet` (1.029 baris), `company_industry.csv`
  (728 baris), `dedup_pairs.csv` (109 pasangan), `summary.json`.
- **Isi:** kolom turunan industri, lokasi, dedup, gaji, dan peran.
- **Status:** selesai; dashboard Hari 6 membaca Parquet ini (bukan MySQL).

---

## CL-014 — Normalisasi capture manual (LinkedIn, Indeed, JobStreet) — *historis*

> Data manual yang dijelaskan di sini sudah dihapus dari dataset bersih final
> (CL-016). Entri ini dipertahankan sebagai jejak keputusan.

- **Masalah:** tiga CSV manual memakai encoding/delimiter tidak seragam
  (`cp1252`, `;`), `posted_date` hanya bulan-tahun (`November 2026`), dan
  JobStreet tidak menyediakan URL/lowongan ID yang dapat disalin.
- **Tindakan:**
  - semua file dikonversi ke UTF-8, delimiter koma, 16 kolom template;
  - `posted_date` bulan-tahun → **tanggal 1 bulan tersebut** (`2026-11-01`);
    ini representasi bulan, bukan tanggal terbit presisi;
  - `source_job_id` kosong → hash SHA-1 deterministik dari
    `title|company|collected_at` (16 karakter);
  - URL kosong → placeholder internal `manual:<source>:<source_job_id>`;
    tidak ada URL eksternal yang dikarang;
  - `collected_at` `dd/mm/yyyy HH:MM` → ISO 8601 WIB (`+07:00`);
  - PII di deskripsi tetap diredaksi oleh `scripts/import_manual.py`.
- **Hasil:** **150 baris** — LinkedIn 50, Indeed 25, JobStreet 75; 0 baris
  dibuang. Rentang `posted_date`: 2026-06-01 … 2026-11-01.
- **Alasan:** PRD melarang penghapusan baris dan tanggal presisi palsu;
  capture manual tetap dipertahankan sebagai sampel triangulasi.
- **Catatan:** data manual **tidak boleh** dipakai untuk tren harian; granularitas
  tanggal hanya bulan.

---

## CL-015 — Override industri untuk sampel manual — *historis*

> Data manual yang dijelaskan di sini sudah dihapus dari dataset bersih final
> (CL-016). Entri ini dipertahankan sebagai jejak keputusan.

- **Masalah:** setelah integrasi, hanya **67/150 (44,7%)** baris manual yang
  teridentifikasi industrinya; 83 baris `Other / Unknown`.
- **Keputusan:** **D-032** — tambahkan 17 override perusahaan yang identitas
  industrinya jelas (mis. Shopee, BINUS Group, Blue Bird Group, AlloFresh,
  Vidio.com, Novo Nordisk, Sido Muncul, Macquarie Group, Metrodata, Protelindo).
  Tidak ada baris yang dihapus dan tidak ada pemilihan berdasarkan hasil.
- **Hasil:** data manual teridentifikasi **85/150 = 56,7%**; sisa 65 `Other / Unknown`.
  Per sumber: LinkedIn 36/50 (72,0%), Indeed 17/25 (68,0%), JobStreet 32/75
  (42,7%).
- **Dampak global:** 20 baris berubah (18 manual + 2 non-manual); `Unknown`
  keseluruhan 4.441 → **4.421/25.069 = 17,64%**.
- **Verifikasi:** `data/clean/postings.parquet` dan MySQL sama-sama menunjukkan
  85/150; `dim_company.industry_id` terisi 6.681/9.137 perusahaan.
- **Audit:** `docs/validation/manual_override_audit.csv` (17 nama, alasan, dan
  jumlah baris terdampak) — dihapus saat pembersihan data manual (CL-016).
- **Status:** selesai secara historis; 64 unit test lolos.

---

## CL-016 — Penghapusan data manual dari dataset bersih (historis, 2026-12-01)

- **Keputusan:** D-034 — dataset final hanya memakai sumber publik non-manual.
- **Tindakan:**
  - menghapus file input manual (`scraping_manual.xlsx`, `data/manual/`,
    `data/interim/manual/`) dan audit override manual
    (`docs/validation/manual_override_audit.csv`);
  - menghapus 150 baris manual (LinkedIn 50, Indeed 25, JobStreet 75) dari
    `data/clean/postings.parquet`;
  - menghapus folder EDA lama `eda_output_no_manual_v2/`;
  - memperbarui `data/clean/summary.json` agar hanya memuat 5 sumber:
    Stapply 23.890, Himalayas 831, Arbeitnow 163, Jobicy 33, Remote OK 2;
    total 24.919 posting; `Other / Unknown` 4.356 (17,48%).
- **Catatan:** dokumentasi keputusan manual (D-032, CL-014, CL-015,
  `docs/data_sourcing.md` §10) tetap disimpan sebagai sejarah dan tidak dipakai
  untuk analisis.
- **Temuan saat penyerahan:** `summary.json` sempat tidak sinkron dengan isi
  Parquet (masih melaporkan 3.672 duplikat / 21.251 unik) karena dedup belum
  dihitung ulang setelah filter non-manual. Diperbaiki di CL-017.

---

## CL-017 — Regenerasi snapshot bersih final (2026-12-30)

- **Tindakan:** menjalankan ulang
  `.\.venv\Scripts\python.exe -m pipeline.build_dataset --block-by-company`
  dari data interim non-manual. Dataset bersih, `company_industry.csv`,
  `dedup_pairs.csv`, dan `summary.json` dihasilkan kembali dari pipeline yang
  sama.
- **Hasil final:**

  | Metrik | Nilai |
  |---|---:|
  | Lowongan | 24.919 |
  | Perusahaan | 9.057 |
  | Lowongan unik | 21.255 |
  | Duplikat ditandai | 3.664 |
  | Grup dedup | 2.001 |
  | Lowongan Data Analyst | 4.822 |
  | `Other / Unknown` | 4.356 (17,48%) |
  | Cakupan gaji | 11,29% |
  | Rentang tanggal posting | 2026-01-01 → 2026-11-25 |

- **Sumber:** Stapply 23.890, Himalayas 831, Arbeitnow 163, Jobicy 33,
  Remote OK 2 (total 24.919; Stapply 95,87%).
- **Peran:** Data Engineer 6.819, Business Analyst 6.583, Data Scientist 5.103,
  Data Analyst 4.822, Analytics Engineer 934, Business Intelligence Analyst 658.
- **Verifikasi:** `scripts/eda_no_manual_v3.py` dan dashboard Streamlit menghasilkan
  angka yang sama dari Parquet; 77 unit test lolos (64 lama + 13 dashboard).
- **Status:** selesai; ini snapshot yang dipakai README, EDA v3, dashboard, dan
  deployment.
