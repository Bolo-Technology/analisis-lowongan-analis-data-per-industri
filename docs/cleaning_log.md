# Cleaning Log

> Setiap keputusan pembersihan dicatat: masalah, jumlah baris terdampak,
> keputusan, alasan. Format mengikuti PRD §4.1.
>
> Status: **Tahap 2 selesai** — profiling 1.029 lowongan unik (2026-11-25);
> pemetaan industri dan dedup fuzzy dikerjakan Hari 3.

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
- **Status:** selesai. Gate 3 `Unknown` < 15% **PASS**.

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

- **Output:** `data/clean/postings.parquet` (1.029 baris), `company_industry.csv`
  (728 baris), `dedup_pairs.csv` (109 pasangan), `summary.json`.
- **Isi:** kolom turunan industri, lokasi, dedup, gaji, dan peran.
- **Status:** selesai; dashboard Hari 6 membaca Parquet ini (bukan MySQL).
