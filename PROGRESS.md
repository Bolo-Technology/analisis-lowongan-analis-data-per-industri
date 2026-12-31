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
5. PowerShell menulis warning untuk keluaran `logging` ke stderr; bukan error.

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

**Aturan tetap:** jika akhir Hari 2 total < 800 baris → aktifkan Rencana B dataset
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
1. **Gerbang G2 LULUS** — 1.029 unik (target 800, target tambahan 1.000) → Rencana B tidak perlu.
2. **Bias portal tinggi** — Himalayas 80,8%; peringkat industri wajib diuji terhadap
   komposisi portal (D-002). RemoteOK (2 baris) tidak layak dibandingkan per sumber.
3. **Tanggal** — rentang 2026-09-30 → 2026-11-25; 12,3% (semua Himalayas) >30 hari.
   Analisis akan melaporkan "semua" vs "14 hari terakhir" (O-008).
4. **Gaji** — cakupan 29,2%, 9 mata uang → median per mata uang (D-005).
5. **Industri 0%** — tidak ada portal yang menyediakan industri perusahaan;
   pemetaan 727 perusahaan adalah pekerjaan utama Hari 3 dan risiko terbesar.

### Kendala
- Prompt UAC memblokir installer MySQL; diselesaikan dengan portable ZIP.
- Himalayas membalas HTTP 429 saat burst; ditangani `Retry-After` (11 detik).
- PowerShell menampilkan blok merah untuk keluaran `logging`/`unittest`; bukan error.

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
1. **Industri:** `Unknown` 113/1.029 = **11,0%** (Gerbang 3 <15% LULUS).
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

---

## Sesi 4 — Ekspansi Stapply + integrasi capture manual (2026-11-26…29) ✅

### Selesai

**Ekspansi historis**
- `stapply/job-postings` (CC0, snapshot 2026-11-23) diambil untuk Jan–Nov 2026:
  25.778 baris data-role → 23.890 valid setelah filter/dedup.
- Data digabung dengan API live (Himalayas, Arbeitnow, Jobicy, RemoteOK).

**Capture manual**
- LinkedIn 50, Indeed 25, JobStreet 75 → **150 baris**.
- CSV dibersihkan ke UTF-8/koma, `posted_date` bulan → tanggal 1, URL kosong
  diganti placeholder internal, `source_job_id` deterministik, `collected_at`
  WIB ISO 8601 (CL-014).
- Semua baris di-import ke interim JSONL dan masuk Parquet/MySQL; **tidak ada
  baris yang dihapus**.

**Snapshot final**
- `data/clean/postings.parquet`: **25.069 posting**, **9.177 perusahaan**,
  **21.397 unik untuk analisis**, **3.672 duplikat** ditandai.
- `Unknown` industri: **4.421/25.069 = 17,64%** (D-031; >15% tapi <25%,
  didokumentasikan).
- Data manual teridentifikasi: **85/150 = 56,7%** setelah 17 override kredibel (D-032);
  LinkedIn 36/50, Indeed 17/25, JobStreet 32/75.

**MySQL**
- `fact_job_posting`: 25.066 baris, 21.397 unique (`is_duplicate = FALSE`).
- Manual: LinkedIn 50, Indeed 25, JobStreet 75; identified 85/150 = 56,7%.
- `dim_company.industry_id`: 6.681/9.137 identified; sinkron dengan Parquet.
- `load.py` dan `load.py --apply-clean` dijalankan ulang.

**Kualitas**
- 64 unit test lolos.
- Dedup tetap memakai ambang 90, jendela ±14 hari, company-prefix blocking.

### Kendala / catatan
1. Stapply adalah snapshot lowongan yang **masih terbuka** pada 2026-11-23;
   distribusi bulanan bukan tren perekrutan (D-030).
2. Manual JobStreet tidak punya URL asli; URL internal tidak boleh dianggap
   tautan publik.
3. `posted_date` manual hanya granularitas bulan (tanggal 1); jangan dipakai
   untuk tren harian.
4. Unknown manual masih 65 baris (43,3%), wajar untuk sampel kecil; jangan
   membuang baris untuk menaikkan persentase.

### Langkah berikut
1. Finalisasi dashboard Streamlit + deploy.
2. README final (angka, caveat, link dashboard).
3. Smoke test dashboard dari Parquet, lalu commit/push.

---

## Sesi 5 - EDA v3 tanpa data manual (2026-11-30)

### Selesai
- Menambahkan `scripts/eda_no_manual_v3.py` dan folder `eda_output_no_manual_v3/`.
- Keluaran: 9 grafik PNG, `eda_v3_summary.json`, dan `README.md`.
- Cakupan EDA: 24.919 posting non-manual, 21.251 unik, 3.668 duplikat ditandai,
  Unknown industri 4.356 (17,48%), Stapply 95,87%.
- Grafik: distribusi industri khusus Analis Data, semua vs unik, volume vs persebaran
  pemberi kerja, konsentrasi pemberi kerja, komposisi peran, lift peran, sensitivitas
  sumber, negara x industri, dan kelengkapan data.
- 150 baris manual tetap disimpan di raw/clean dataset, tetapi tidak dipakai
  di EDA ini.

### Temuan utama
- Data Analyst-only: Technology 27,35%; Finance dan Consulting masing-masing
  9,44%; Healthcare 8,83%; Logistics 6,28%.
- Technology tetap peringkat pertama setelah dedup (42,1% -> 41,2%).
- Technology punya 10.481 posting dari 2.772 perusahaan (3,78 posting/perusahaan),
  jadi volumenya tidak hanya berasal dari sedikit perusahaan.
- Lift: Data Engineer 1,30x di Technology; Business Analyst 1,65x di Consulting;
  Data Analyst 2,77x di Education.
- Tanpa Stapply (n=1.029): Technology turun dari 42,1% ke 31,0%; Consulting naik
  dari 8,6% ke 15,0%; Healthcare naik dari 6,1% ke 12,1%.
- Mode kerja dan senioritas tidak layak untuk klaim populasi karena cakupannya rendah.

### Catatan
- Tidak ada perubahan pada dataset, MySQL, atau pipeline.
- Analisis gaji tetap dikecualikan; gaji hanya muncul di grafik kelengkapan
  sebagai cek kualitas data.

### Langkah berikut
1. Siapkan export Power BI dari Parquet/CSV yang sudah bersih.
2. Buat `.pbix`, publish, dan update D-033/README.

---

## Sesi 6 - Bersihkan data manual dan filter dataset (2026-12-01)

### Selesai
- Menghapus folder EDA lama: `eda_output_no_manual_v2/` (9 chart PNG, dianggap sudah digantikan v3).
- Menghapus file data manual: `scraping_manual.xlsx`, `data/manual/`, `data/interim/manual/`.
- Menghapus `docs/validation/manual_override_audit.csv` (audit 17 override manual).
- Filter `data/clean/postings.parquet` untuk menyertakan hanya posting non-manual: 24.919 baris (dari 25.069), 150 baris manual dihapus.
- Memperbarui `data/clean/summary.json` dengan angka terbaru: n_postings=24.919, sumber hanya 5 (stapply, himalayas, arbeitnow, jobicy, remoteok), unknown_industry_share=17,48%.
- Memperbarui `README.md` untuk mencerminkan bahwa dataset bersih tanpa data manual.

### Catatan
- Dataset `data/clean/postings.parquet` sekarang hanya berisi 24.919 posting non-manual.
- **Koreksi (Sesi 7):** setelah filter non-manual, `summary.json` masih memuat hasil dedup lama (`n_duplicates=3.672`, `n_unique_for_analysis=21.251`) dan belum sinkron dengan Parquet. Pipeline baru dijalankan ulang di Sesi 7; angka final: 3.664 duplikat, 21.255 unik, 9.057 perusahaan.
- Semua chart EDA v3 di `eda_output_no_manual_v3/` bersifat non-manual dan siap untuk deploy dashboard.
- Sisa dokumentasi mengenai manual (D-001 hingga D-032, cleaning_log.md, data_sourcing.md §10) tetap dijaga sebagai catatan sejarah, bukan data analisis.

### Langkah berikut (historis)
1. Lanjutkan ke pembuatan `.pbix` Power BI dari `data/clean/postings.parquet` (versi non-manual) — **dibatalkan di Sesi 7**, diganti Streamlit.
2. Smoke test dashboard dari parquet yang sudah difilter.
3. Commit dan push perubahan ke repo.

---

## Sesi 7 - Penyerahan final: Streamlit dashboard & pembersihan repo (2026-12-30)

### Selesai
- **Dashboard Streamlit + Plotly** (D-033): `dashboard/app.py`, `dashboard/data.py`, `.streamlit/config.toml`. Membaca `data/clean/postings.parquet` langsung, tidak query MySQL. Satu halaman dengan filter Sumber/Industri/Negara/Tampilan terdeduplikasi, 5 KPI, 8 grafik (distribusi industri Analis Data, komposisi peran, semua peran vs Analis Data, heatmap lift, sensitivitas sumber, kelengkapan, konsentrasi pemberi kerja, komposisi sumber), tabel ringkasan, dan catatan metodologi.
- **Tes dashboard:** 13 unit test baru di `tests/test_dashboard_data.py`; total **77 test lolos**. `AppTest` Streamlit: 0 exception, 5 metrik, 8 grafik; health check server `ok`.
- **Hapus artefak usang:** `dashboard1.pbix`, `powerbi_export/`, `scripts/export_powerbi.py`, `scripts/import_manual.py`, `add_overrides.py`, `test scrap manual linkedin.txt`, `eda_report.json`, `eda_comparison.json`, `data/clean/summary_before_blocked.json`, `data/clean/summary_before_expand.json`.
- **Regenerasi data bersih:** `pipeline.build_dataset --block-by-company` dijalankan ulang dari interim non-manual; `summary.json` sinkron: 24.919 posting, 9.057 perusahaan, 21.255 unik, 3.664 duplikat, 4.822 Data Analyst, `Other / Unknown` 4.356 (17,48%), 5 sumber.
- **EDA v3 disegarkan:** `scripts/eda_no_manual_v3.py` dijalankan ulang; `eda_output_no_manual_v3/README.md` dan `eda_v3_summary.json` memakai angka final.
- **Dokumentasi disinkronkan:** `README.md` ditulis ulang untuk dataset non-manual + Streamlit; `docs/decision_log.md` menambah D-033/D-034/D-035 dan menutup pertanyaan terbuka; `docs/cleaning_log.md` menambah CL-016/CL-017 dan menandai CL-014/CL-015 historis; `docs/data_sourcing.md` §10 ditandai historis; `PRD.md`/`PLAN.md` diberi banner dokumen perencanaan historis.
- **Housekeeping:** `LICENSE` (MIT), screenshot `docs/figures/dashboard_preview.png`, `.gitignore` mencakup artefak Power BI/secrets, hapus `dashboard/.gitkeep`.

### Kendala / catatan
- Remote GitHub belum dikonfigurasi (`git remote -v` kosong) dan kredensial tidak tersedia, jadi commit dibuat lokal; push dan deploy Streamlit Community Cloud menunggu pemilik repo.
- Angka di dokumen historis (D-001–D-032, CL-014/CL-015, §10 data_sourcing) sengaja tidak diubah karena mendokumentasikan snapshot saat keputusan dibuat; sudah ditandai historis.

### Langkah berikut
1. Tambahkan remote GitHub (`git remote add origin ...`), push, dan deploy di Streamlit Community Cloud dengan main file `dashboard/app.py`.
2. Opsional: aktifkan URL publik di README setelah deploy.
