# PROGRESS

> Ringkasan per sesi agar sesi baru bisa dimulai tanpa membaca riwayat panjang.
> Format: apa yang selesai, keputusan, kendala, langkah berikut.

---

## Sesi 1 — 2026-11-25 (Hari 1) ✅

### Selesai

**Environment**
- Python 3.15 di `C:\Python315` **rusak**: tidak ada folder `Lib` (standard library),
  `pip` tidak tersedia, `sys.prefix` salah. Solusi: pasang **Python 3.12.10** via
  winget (scope user) + virtual environment `.venv`.
- Stack terpasang & terkunci: pandas 3.1.1, numpy 2.5.5, scikit-learn 1.9.1,
  scipy 1.18.1, statsmodels 0.15.0, streamlit 1.67.0, plotly 7.2.0,
  pyarrow 26.0.1, rapidfuzz 3.14.6, requests 2.34.2, beautifulsoup4 4.15.0.
  `requirements.txt` berisi 130 paket terkunci.

**Scaffold (PRD §10.8)**
- Folder: `data/{raw,interim,clean}`, `sql/`, `scraper/`, `notebooks/`,
  `dashboard/`, `mapping/`, `docs/`, `tests/`.
- File: `PLAN.md`, `README.md`, `PROGRESS.md`, `.gitignore`, `.env.example`,
  `requirements.in`, `requirements.txt`.

**Dokumentasi**
- `docs/data_sourcing.md`: matriks 8 sumber + kutipan robots.txt + ketentuan API
  Arbeitnow + hasil uji nyata.
- `docs/decision_log.md`: D-001…D-012 (keputusan terkunci).
- `docs/cleaning_log.md`: template + CL-001 (redaksi PII) sudah berlaku.
- `mapping/industry_taxonomy.csv`: 14 kategori industri.

**Scraper**
- `scraper/base.py`: `BaseSource` dengan rate limit, retry/backoff, penanganan
  401/403 tanpa retry, penyimpanan payload mentah + SHA-256 + manifest,
  JSONL normalisasi, `rejected.jsonl` untuk audit, dan scrape log.
- `scraper/filters.py`: 6 role family, pencocokan frasa, normalisasi aksen
  (mendukung judul ID/DE/ES/FR).
- `scraper/text.py`: HTML → teks (tag inline tidak memecah kata) + redaksi PII.
- `scraper/sources/arbeitnow.py`: adapter pertama.
- `scraper/run.py`: CLI (`--list`, `--source`, `--max-pages`, `--all`, `--dry-run`).
- `tests/`: **13 unit test lolos** (filter peran + normalisasi/redaksi).

**Pengumpulan nyata**
- Run `20261125T041945Z`: 2 halaman, 600 item, **16 lolos filter**, 0 email
  tersisa, 2 telepon teredaksi.
- Sampel teredaksi: `data/raw/samples/arbeitnow_sample.json` (3 record).
- Log: `data/raw/_logs/scrape_log.jsonl`.

### Hasil uji adapter

| Metrik | Nilai |
|--------|-------|
| Item diterima | 600 |
| Lolos filter peran | 16 (**2,7%**) |
| Data Analyst | 2 (0,3%) |
| Data Engineer / Business Analyst / Data Scientist / Analytics Engineer | 7 / 4 / 2 / 1 |
| Overlap slug halaman 1 vs 2 | 0 |
| Kedalaman feed | ~7 hari (18–25 Nov 2026); halaman 40 kosong |
| Sisa email di teks | 0 |

### Keputusan
- **Remotive ditolak** — `robots.txt`: `Disallow: /api/*`.
- **Arbeitnow dipakai** — robots `Allow: /`, API publik, minta atribusi + link balik.
- `remote = false` → `Unknown`, bukan `Onsite` (D-009).
- Raw payload lokal, tidak di-commit; sampel teredaksi di-commit (D-008).

### Kendala & temuan penting
1. **Yield peran data Arbeitnow rendah (2,7%).** Satu snapshot penuh
   (±5.000–6.000 lowongan) diperkirakan hanya memberi **±130–170 lowongan data**
   dan **±15–20 Data Analyst**. → Arbeitnow = **sumber pendukung**, bukan penopang
   utama. Hari 2 wajib memprioritaskan sumber dengan pencarian terfilter.
2. **Feed Arbeitnow bergulir ~7 hari.** Perlu snapshot harian agar tidak ada
   lowongan yang terlewat; halaman kosong menghentikan iterasi otomatis.
3. **Ukuran halaman tidak konsisten** (150–300 item) tetapi tidak ada overlap pada
   halaman yang diuji. Dedup tetap wajib.
4. `git` belum terpasang dan repo belum diinisialisasi (open question O-002).
   `.gitignore` sudah disiapkan.
5. PowerShell menulis warning untuk output `logging` ke stderr; bukan error.

### Langkah berikut (Hari 2 — direvisi berdasarkan temuan)
1. **RemoteOK adapter** — robots allow, `Crawl-delay: 1`, wajib atribusi + link
   balik; cocok karena tech-focused sehingga yield peran data lebih tinggi.
2. **Pilih 1 portal Indonesia** (Kalibrr/Dealls/Glints). Baca ToS manual lebih
   dulu; gunakan halaman pencarian "data analyst" agar density tinggi.
   Jika ToS tidak jelas → jangan dipakai.
3. **Snapshot penuh Arbeitnow** (opsional, bisa dijalankan di background):
   `--source arbeitnow --max-pages 50` (berhenti otomatis).
4. `notebooks/01_profiling.ipynb`: kelengkapan field per sumber + keputusan G5.
5. `sql/schema.sql` + ERD + `load.py` idempoten.

**Aturan tetap:** jika akhir Hari 2 total < 800 baris → aktifkan Plan B dataset
publik (ditandai `portal_name = 'public_dataset'`).

---

## Sesi 2 — 2026-11-25 (Hari 2) ✅

### Selesai

**Sumber data (4 dipakai)**
- `RemoteOK` — feed 100 lowongan, tanpa paginasi; atribusi + link follow wajib.
- `Jobicy` — API terdokumentasi, cursor pagination, 1 req/detik; sumber terbaik
  untuk gaji (63,6%) dan level.
- `Himalayas` — API publik, 20 item/halaman, 6 query kata kunci; sumber volume
  utama (831 unik).
- `Arbeitnow` — snapshot penuh (35 halaman, 6.163 item) sebagai pembanding Eropa.
- Kalibrr & Dealls **ditunda** (ToS tidak terverifikasi); Remotive/LinkedIn/Indeed
  tetap ditolak.

**Pengumpulan (10 run)**
- 7.965 item diambil → 1.077 lolos filter → **1.029 unik** setelah dedup portal.
- 317 Data Analyst (30,8%), 224 Data Scientist, 196 Business Analyst,
  165 Data Engineer, 79 Analytics Engineer, 48 BI Analyst.
- PII: 9 email + 12 telepon teredaksi; scan ulang = 0.
- 48 baris duplikat portal digabung; 7 grup duplikat lintas portal terdeteksi
  (pencocokan persis) → akan diflag, bukan dihapus.

**MySQL**
- Installer MSI tertahan prompt admin → beralih ke **MySQL portable 8.4.9**
  (`.tools/`, port 3307, tanpa admin); dikelola `scripts/mysql.ps1`.
- `sql/schema.sql`: star schema + seed + `v_postings_analysis`; view memakai
  `LEFT JOIN` industri agar baris `Unknown` tidak hilang.
- `load.py`: upsert idempoten, `--init`, `--sync-scrape-log`; dijalankan dua kali
  → tetap **1.029** baris (0 insert pada run kedua), `raw_scrape_log` = 10.
- Normalisasi periode gaji: 288 `yearly`, 12 `monthly`, 729 tanpa gaji.

**Profiling & dokumentasi**
- `notebooks/01_profiling.ipynb` dieksekusi: volume, kelengkapan field, role mix,
  rentang tanggal, cakupan gaji, duplikasi, yield per query, scan PII.
- Artefak: `docs/profiling/{source_summary,field_completeness,role_mix,himalayas_query_yield}.csv`
  + `gate_summary.json`.
- `docs/data_sourcing.md` diperbarui (matriks + ketentuan API + hasil nyata).
- `docs/decision_log.md`: D-013…D-022; O-001/O-002 selesai.
- `docs/cleaning_log.md`: CL-001…CL-009 dengan jumlah baris.
- `docs/setup_mysql.md` + `scripts/mysql.ps1`.
- Unit test: **26 lolos**.

### Temuan penting
1. **Gate G2 PASS** — 1.029 unik (target 800, stretch 1.000) → Plan B tidak perlu.
2. **Bias portal tinggi** — Himalayas 80,8%; ranking industri wajib diuji terhadap
   komposisi portal (D-002). RemoteOK (2 baris) tidak layak dibandingkan per sumber.
3. **Tanggal** — rentang 2026-09-30 → 2026-11-25; 12,3% (semua Himalayas) >30 hari.
   Analisis akan melaporkan "semua" vs "14 hari terakhir" (O-008).
4. **Gaji** — cakupan 29,2%, 9 mata uang → median per mata uang (D-005).
5. **Industri 0%** — tidak ada portal yang menyediakan industri perusahaan;
   pemetaan 727 perusahaan adalah pekerjaan utama Hari 3 dan risiko terbesar.

### Kendala
- Prompt UAC memblokir installer MySQL; diselesaikan dengan portable ZIP.
- Himalayas membalas HTTP 429 saat burst; ditangani `Retry-After` (11 detik).
- PowerShell menampilkan blok merah untuk output `logging`/`unittest`; bukan error.

### Langkah berikut (Hari 3)
1. **Pemetaan industri** 727 perusahaan: kamus manual + aturan kata kunci; ukur
   cakupan dan `Unknown` (target <15%, batas 25%).
2. **Dedup fuzzy** (rapidfuzz, ambang 90 / review 80–90) + isi `is_duplicate`.
3. **Snapshot analisis** `data/clean/postings.parquet` dari view MySQL.
4. Mulai notebook analisis D1 (industri) dan D2 (peran), dengan uji statistik
   dijelaskan sebelum dijalankan.
5. Commit Git pertama (repo lokal).

---

## Sesi 3 — Hari 3: kualitas data (2026-11-25)

### Yang dikerjakan
- `mapping/industry_rules.py`: pemetaan 4 lapis (override → nama → aturan teks →
  Unknown), normalisasi HTML/aksen, pencocokan stem + akhiran, aturan nama
  perusahaan berurutan, kamus Jerman/Spanyol.
- `mapping/company_overrides.csv`: **355 override manual** (nama → industri + alasan).
- `mapping/location_rules.py`: kamus 164 negara + 90 kota, alias, multi-negara,
  region_group (North America, Europe, Latin America, dst.).
- `pipeline/`: `dataset.py` (loader + normalisasi), `industry.py` (agregasi per
  perusahaan), `dedup.py` (eksak + fuzzy + guard + union-find + sensitivitas),
  `build_dataset.py` (Parquet + CSV audit + summary).
- `data/clean/`: `postings.parquet` (1.029 baris), `company_industry.csv`,
  `dedup_pairs.csv`, `summary.json`.
- `docs/validation/`: audit 50 industri + 50 dedup + `validation_summary.json`.
- Unit test: **64 lolos** (industry, location, dedup, industry aggregation).

### Hasil
1. **Industri:** `Unknown` 113/1.029 = **11,0%** (Gate 3 <15% PASS).
   Distribusi: Technology 298, Consulting 151, Healthcare 123, Finance 107,
   Media 49, E-commerce 46, Government 40, Manufacturing 28, Logistics 23.
2. **Lokasi:** 0,7% tak dikenali; 92 baris multi-negara; US 444, UK 85,
   Germany 68, Canada 48, India 47.
3. **Dedup:** 70 baris duplikat (6,8%) dalam 47 grup; precision **0,96**.
   Sensitivitas 85/90/95 → 93/70/54 duplikat.
4. **Snapshot:** 959 lowongan unik siap dianalisis (1.029 − 70 duplikat).

### Kendala
- Lapisan aturan industri hanya 72% precision; perusahaan jasa TI/konsultan
  sering terbaca sebagai Technology. Override manual menutup sebagian besar
  kasus penting (precision 100%).
- Dedup fuzzy menghasilkan false positive saat level senioritas berbeda;
  ditambahkan guard level/req-id.
- MySQL native (port 3306) belum punya database `da_industry_analysis`;
  `load.py` belum dijalankan ulang.

### Langkah berikut (Hari 4)
1. Notebook EDA deskriptif D1–D5 + figur.
2. Cek bias portal (industri × portal) wajib.
3. Cross-check 3 angka SQL vs pandas.
