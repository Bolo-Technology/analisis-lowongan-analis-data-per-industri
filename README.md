# Analisis Lowongan Analis Data per Industri — Proyek Data End-to-End

Studi portofolio yang menggabungkan proses *data engineering* ringan dan analisis
eksploratif: mengumpulkan lowongan dari API publik dan dataset CC0, menormalisasi data,
menandai duplikat, memetakan perusahaan ke industri, lalu menyajikannya dalam dashboard
Streamlit. Menekankan transparansi bias sumber, keterbatasan data, dan interpretasi
tanpa klaim kausal.

**Pertanyaan utama:** *Industri apa yang paling banyak membuka lowongan Analis Data?*

> **Status: siap diserahkan (30-12-2026).** Snapshot bersih final: **24.919 lowongan
> non-manual**, **9.057 perusahaan**, **21.255 lowongan unik** untuk analisis, dan
> **4.356 (`17,48%`) lowongan berindustri `Other / Unknown`**. Sampel capture manual
> 150 baris sebelumnya sudah dihapus; dataset, EDA, dan dashboard hanya memakai sumber
> non-manual.

![Pratinjau dashboard Streamlit](docs/figures/dashboard_preview.png)

*Pratinjau `dashboard/app.py` (filter bawaan, snapshot penuh 24.919 lowongan).*

## Ringkasan dalam 2 menit

1. **Yang saya bangun:** pipeline end-to-end (pengumpulan → normalisasi → pemetaan
   industri → deduplikasi → Parquet bersih) ditambah dashboard interaktif yang membaca
   snapshot bersih yang sudah di-commit secara langsung.
2. **Apa kata data:** Teknologi adalah industri terbesar untuk lowongan Analis Data
   (`1.319`, `27,35%`), tetapi jauh lebih kecil dibandingkan porsinya pada seluruh
   peran data (`42,06%`). Keuangan & Perbankan dan Konsultan & Layanan Profesional
   sama-sama di posisi kedua (`455`, `9,44%`), disusul Kesehatan & Farmasi (`426`,
   `8,83%`) dan Logistik & Transportasi (`303`, `6,28%`).
3. **Kenapa angkanya bisa dipercaya:** duplikat ditandai (tidak dihapus), bias sumber
   ditunjukkan secara terbuka (Stapply `95,87%` dari data), sel berukuran kecil
   disembunyikan, dan dashboard menampilkan `n` di setiap tampilan.
4. **Yang tidak diklaim:** tidak ada pernyataan kausal, tidak ada analisis gaji
   (cakupan `11,29%`, mata uang berbeda), dan hitungan bulanan Stapply **bukan** tren
   perekrutan (snapshot hanya berisi lowongan yang masih terbuka pada 23-11-2026).

## Dashboard interaktif

Dashboard publik memakai **Streamlit + Plotly** (`dashboard/app.py`), dengan fungsi
bantu murni di `dashboard/data.py` dan unit test di `tests/test_dashboard_data.py`.
Dashboard membaca `data/clean/postings.parquet` secara langsung dan **tidak pernah
mengakses MySQL**, sehingga bisa dijalankan lokal maupun di Streamlit Community Cloud
tanpa database.

Yang ditampilkan dalam satu halaman:

- filter sidebar: Sumber, Industri, Negara, dan tombol **Tampilan terdeduplikasi**
  (mengecualikan baris dengan `is_duplicate = True`);
- lima kartu KPI: lowongan, lowongan unik, perusahaan, lowongan Analis Data, dan
  pangsa industri `Other / Unknown`;
- distribusi industri untuk Analis Data, komposisi peran per industri, pangsa industri
  semua peran vs Analis Data, heatmap lift peran, sensitivitas sumber (semua sumber vs
  tanpa Stapply), kelengkapan data per sumber, konsentrasi pemberi kerja, dan komposisi
  sumber;
- tabel ringkasan industri yang bisa dibuka dan catatan metodologi/keterbatasan.

### Menjalankan secara lokal

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Di macOS/Linux, gunakan `python -m streamlit run dashboard/app.py` setelah mengaktifkan
virtual environment. Aplikasi terbuka di `http://localhost:8501`; tidak memerlukan nilai
`.env` maupun koneksi MySQL.

### Deploy ke Streamlit Community Cloud

1. Push repositori ini ke GitHub (lihat [Catatan penyerahan](#catatan-penyerahan)).
2. Di Streamlit Community Cloud, buat aplikasi yang menunjuk ke repositori.
3. Atur **Main file path** ke `dashboard/app.py` dan pertahankan `requirements.txt`
   sebagai file dependensi.
4. Kosongkan secrets: aplikasi cukup membutuhkan `data/clean/postings.parquet` dan
   `.streamlit/config.toml` yang sudah di-commit.

## Temuan utama

| Pertanyaan | Temuan (sampel terkumpul) |
|---|---|
| Di mana lowongan Analis Data terkonsentrasi? | Teknologi `1.319` (`27,35%`, `n = 4.822` lowongan Analis Data); Keuangan & Perbankan `455` (`9,44%`); Konsultan & Layanan Profesional `455` (`9,44%`); Kesehatan & Farmasi `426` (`8,83%`); Logistik & Transportasi `303` (`6,28%`). `Other / Unknown` sebesar `924` (`19,16%`) dan tetap masuk penyebut. |
| Apakah permintaan Analis Data berbeda dari komposisi semua peran? | Ya: Teknologi `42,06%` dari semua lowongan tetapi `27,35%` dari lowongan Analis Data. Keuangan & Perbankan (`9,29%` semua vs `9,44%` Analis Data), Konsultan (`8,56%` vs `9,44%`), dan Kesehatan (`6,14%` vs `8,83%`) relatif lebih terwakili pada tampilan Analis Data. |
| Apakah deduplikasi mengubah peringkat? | Tidak: Teknologi `42,06%` dari semua lowongan dan `41,17%` dari lowongan unik. Duplikat ditandai dengan `is_duplicate` dan tetap disimpan. |
| Apakah satu pemberi kerja mendominasi Teknologi? | Tidak: Teknologi memiliki `10.481` lowongan dari `2.772` perusahaan (`~3,78` lowongan per perusahaan); pangsa 5 pemberi kerja teratasnya `12,0%`. Di semua industri yang diketahui, konsentrasi 5 teratas `6,36%`; lebih tinggi di Pemerintahan & Sektor Publik (`30,7%`) dan Telekomunikasi (`67,4%`, `n = 46` kecil). |
| Seberapa kuat bias sumber? | Stapply menyumbang `95,87%` lowongan. Tanpa Stapply (`n = 1.029`), Teknologi turun dari `42,06%` ke `31,00%`, sementara Konsultan naik dari `8,56%` ke `14,97%` dan Kesehatan dari `6,14%` ke `12,05%`. Teknologi tetap di posisi pertama, tetapi keunggulannya sebagian dipengaruhi komposisi sumber. |
| Peran apa yang berlebih di industri mana? | Lift = pangsa peran dalam industri ÷ pangsa peran keseluruhan. Insinyur Data `1,30x` di Teknologi, Analis Bisnis `1,65x` di Konsultan & Layanan Profesional, dan Analis Data `2,77x` di Pendidikan. Deskriptif, bukan kausal. |

Grafik dan temuan lengkap ada di [`eda_output_no_manual_v3/`](eda_output_no_manual_v3/README.md);
tampilan yang sama tersedia secara interaktif di dashboard.

## Sumber data

Dataset final: lima sumber publik, tanpa baris capture manual.

| Sumber | Akses | Kontribusi | Atribusi |
|---|---|---|---|
| [Himalayas](https://himalayas.app) | API JSON publik | Volume; senioritas; sebagian gaji | Tautan ke lowongan di Himalayas |
| [Arbeitnow](https://www.arbeitnow.com) | API JSON publik | Pembanding Eropa (mayoritas Jerman) | Tautan balik ke Arbeitnow |
| [Jobicy](https://jobicy.com) | API JSON publik | Metadata gaji + level | Kredit + tautan ke Jobicy |
| [Remote OK](https://remoteok.com) | API JSON publik | Pembanding kecil AS/remote | Ikuti tautan balik + sebut Remote OK |
| [Stapply](https://data.stapply.ai) | Dataset Hugging Face (`stapply/job-postings`, CC0 1.0) | Snapshot historis Jan–Nov 2026 | Kredit Stapply + tautan ke dataset |

Scraping otomatis **tidak** dipakai pada LinkedIn, Indeed, JobStreet, atau Glints.
Remotive dikecualikan karena `robots.txt`-nya melarang `/api/*`. Sampel capture manual
150 baris sebelumnya (LinkedIn/Indeed/JobStreet) sudah dihapus dari dataset bersih
final; sampel itu hanya disimpan sebagai dokumentasi historis di
[`docs/data_sourcing.md`](docs/data_sourcing.md) §10 dan
[`docs/cleaning_log.md`](docs/cleaning_log.md) CL-014/CL-015.

### Komposisi sumber (snapshot bersih final)

| Sumber | Lowongan | Pangsa |
|---|---:|---:|
| Stapply (snapshot CC0) | 23.890 | 95,87% |
| Himalayas | 831 | 3,33% |
| Arbeitnow | 163 | 0,65% |
| Jobicy | 33 | 0,13% |
| Remote OK | 2 | 0,01% |
| **Total** | **24.919** | **100,00%** |

## Dataset bersih

Dibangun oleh `pipeline/build_dataset.py` dari data JSONL interim yang sudah
dinormalisasi:

```powershell
.\.venv\Scripts\python.exe -m pipeline.build_dataset --block-by-company
```

Menghasilkan `data/clean/postings.parquet`, `company_industry.csv`, `dedup_pairs.csv`,
dan `summary.json`. Pemetaan industri memiliki empat lapis (override perusahaan → aturan
nama perusahaan → skor kata kunci → `Other / Unknown`); deduplikasi menggabungkan kunci
persis perusahaan+judul dengan pencocokan fuzzy pada ambang 90 (jendela `±14` hari)
ditambah penjaga senioritas/requisition. Duplikat **ditandai, bukan dihapus**. Payload
mentah dan interim di-gitignore karena alasan ukuran/PII, jadi clone baru mereproduksi
semua analisis dari Parquet bersih yang sudah di-commit; menjalankan ulang pengumpulan
memerlukan akses sumber yang dijelaskan di `docs/data_sourcing.md`.

| Metrik | Nilai final |
|---|---:|
| Lowongan | **24.919** |
| Perusahaan | **9.057** |
| Lowongan unik untuk analisis | **21.255** |
| Duplikat ditandai | **3.664** (2.001 grup) |
| Industri `Other / Unknown` | **4.356 (17,48%)** |
| Lowongan Analis Data | **4.822** (`19,35%` dari semua lowongan) |
| Rentang tanggal posting | 2026-01-01 → 2026-11-25 |
| Cakupan gaji | 11,29% (mata uang berbeda; tidak dianalisis) |

Komposisi peran: Insinyur Data `6.819`, Analis Bisnis `6.583`, Ilmuwan Data `5.103`,
Analis Data `4.822`, Insinyur Analitik `934`, Analis Business Intelligence `658`.

## Peta repositori

```text
dashboard/                  aplikasi Streamlit + fungsi data/metrik murni
.streamlit/config.toml      tema dashboard dan konfigurasi server headless
data/clean/                 snapshot Parquet final + CSV audit + summary.json
pipeline/                   pipeline build, dedup, dan pemetaan industri
scraper/                    kolektor API publik dan aturan peran/lokasi/teks
mapping/                    taksonomi industri, aturan kata kunci, override perusahaan
scripts/                    impor Stapply, EDA v3, audit, helper MySQL
sql/schema.sql, load.py     skema bintang MySQL opsional + loader (dashboard tidak pernah mengaksesnya)
notebooks/                  notebook profiling
eda_output_no_manual_v3/    9 grafik EDA siap presentasi + ringkasan + README
docs/                       sourcing, cleaning log, validasi, pratinjau
tests/                      unit test offline (pipeline + dashboard)
```

## Dokumen

| File | Tujuan |
|---|---|
| [`docs/cleaning_log.md`](docs/cleaning_log.md) | Langkah pembersihan dan jumlah baris (CL-001–CL-017); CL-014/CL-015 ditandai historis |
| [`docs/data_sourcing.md`](docs/data_sourcing.md) | Tinjauan robots.txt/ToS, ketentuan API, volume, bias sumber; §10 capture manual historis |
| [`docs/setup_mysql.md`](docs/setup_mysql.md) | Setup MySQL opsional (service terpasang atau server portabel) |
| [`docs/ERD/erd.mmd`](docs/ERD/erd.mmd) | Diagram ER Mermaid untuk skema bintang opsional |
| [`docs/validation/`](docs/validation/) | Audit label industri dan pasangan dedup |
| [`eda_output_no_manual_v3/README.md`](eda_output_no_manual_v3/README.md) | Panduan grafik dan temuan EDA v3 |
| [`PROGRESS.md`](PROGRESS.md) | Catatan progres per sesi |

## Pipeline dan MySQL opsional

```text
API + ekstrak Stapply
  → data/raw (payload immutable + manifest; gitignore)
  → data/interim/**/postings_*.jsonl (ternormalisasi, PII diredaksi; gitignore)
  → pipeline/build_dataset.py
  → data/clean/postings.parquet + CSV audit + summary.json
  → dashboard/app.py (Streamlit, membaca Parquet) + skrip EDA
  → opsional load.py → skema bintang MySQL
```

Dashboard **tidak pernah** terhubung ke MySQL. MySQL adalah lapisan relasional opsional
khusus portofolio:

```powershell
.\.venv\Scripts\python.exe load.py --init          # destruktif: bangun ulang skema + seed
.\.venv\Scripts\python.exe load.py                 # upsert idempoten; aman dijalankan ulang
.\.venv\Scripts\python.exe load.py --sync-scrape-log
.\.venv\Scripts\python.exe load.py --apply-clean   # industri, lokasi, flag dedup
```

Skemanya adalah model bintang kecil (`sql/schema.sql`): `fact_job_posting` plus
`dim_company`, `dim_industry`, `dim_role`, `dim_portal`, `dim_location`,
`dim_work_mode`, `dim_seniority`, `dim_skill`, dan `bridge_posting_skill`. Duplikat
**ditandai** (`dedup_key`, `is_duplicate`), bukan dihapus. MySQL dan Parquet yang
di-commit mencerminkan snapshot non-manual final yang sama; `load.py --apply-clean`
menyegarkan skema setelah rebuild pipeline.

## Mengumpulkan data (opsional, jalankan ulang)

```powershell
# Konfigurasi: salin .env.example ke .env lalu ubah nilainya
Copy-Item .env.example .env

# Daftar sumber yang disetujui
.\.venv\Scripts\python.exe -m scraper.run --list

# Smoke test (tidak menulis file)
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 1 --dry-run

# Pengumpulan API langsung
.\.venv\Scripts\python.exe -m scraper.run --source remoteok
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 10
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 20 --param "q=data analyst"
.\.venv\Scripts\python.exe -m scraper.run --source arbeitnow --max-pages 50
```

Skrip ekstraksi/impor Stapply adalah `scripts/extract_stapply.py` dan
`scripts/import_stapply.py` (memerlukan Parquet Stapply yang di-gitignore seperti
dijelaskan di `docs/data_sourcing.md` §9.5).

## Pengujian dan EDA

```powershell
# Unit test offline (tidak memerlukan jaringan)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Buat ulang grafik + ringkasan EDA v3 dari Parquet bersih final
.\.venv\Scripts\python.exe scripts\eda_no_manual_v3.py
```

Hasil saat ini: **77 test lulus** (64 test pipeline/helper + 13 test metrik dashboard).
Pengecekan smoke Streamlit: `AppTest` melaporkan 0 exception dengan 5 metrik dan 8
grafik Plotly; `/_stcore/health` mengembalikan `ok`.

## Keterbatasan

- **Stapply adalah snapshot lowongan yang masih terbuka pada 23-11-2026**, bukan arsip
  lengkap semua lowongan yang pernah terbit. Hitungan bulanan **bukan** tren perekrutan.
- **Bias sumber:** Stapply `95,87%` dari lowongan dan sumber kecil (Remote OK: 2
  lowongan) tidak cukup untuk perbandingan tingkat sumber. Mengeluarkan Stapply mengubah
  komposisi industri (Teknologi `42,06% → 31,00%`), jadi peringkat menggambarkan sampel
  terkumpul, bukan pasar kerja global.
- **Industri diinferensi:** tidak ada portal yang menyediakan industri pemberi kerja;
  `17,48%` tetap `Other / Unknown` setelah pemetaan empat lapis.
- **Cakupan mode kerja dan senioritas** terlalu rendah untuk klaim populasi.
- **Gaji** dikecualikan dari analisis (cakupan `11,29%`, mata uang berbeda); hanya tampil
  sebagai cek kelengkapan.
- **Tidak ada klaim kausal.** Semua temuan adalah asosiasi deskriptif dalam sampel
  terkumpul.
- **Tautan deployment** belum aktif: repositori sudah di-commit lokal dan siap untuk
  Streamlit Community Cloud setelah remote GitHub terhubung.

## Etika data

- Hanya sumber yang `robots.txt`/ketentuannya mengizinkan akses yang dipakai; Remotive
  dikecualikan dan LinkedIn/Indeed/JobStreet/Glints tidak di-scrape otomatis.
- Data pribadi (email/nomor telepon recruiter) diredaksi saat normalisasi.
- Request dibatasi lajunya, mengidentifikasi proyek secara jujur, dan mematuhi
  `Crawl-delay` / `Retry-After`.
- Payload mentah disimpan lokal dan di-gitignore; hanya sampel yang sudah diredaksi dan
  snapshot analisis bersih yang di-commit.

## Atribusi

Data lowongan dari **Himalayas** (https://himalayas.app), **Arbeitnow**
(https://www.arbeitnow.com), **Jobicy** (https://jobicy.com), **Remote OK**
(https://remoteok.com), dan **Stapply** (https://data.stapply.ai, CC0 1.0). Tautan
sumber dipertahankan di setiap lowongan dan diulang di dashboard. Tidak ada logo portal
yang dipakai.

## Lisensi

Kode dan dokumentasi: [MIT](LICENSE). Data sumber tetap mengikuti ketentuan dan
persyaratan atribusi masing-masing sumber di atas.
