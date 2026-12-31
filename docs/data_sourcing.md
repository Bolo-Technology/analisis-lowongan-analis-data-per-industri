# Sumber Data — Keputusan dan Catatan Sumber Data

> Diperiksa: **2026-11-25** · Metode: `robots.txt` diambil langsung dari domain
> masing-masing, dokumentasi API dibaca, lalu setiap kandidat diuji dengan
> panggilan nyata sebelum dipakai. Halaman ToS yang panjang **belum** dibaca baris
> per baris kecuali disebutkan; status "ToS manual" berarti sumber tidak boleh
> dipakai sebelum pemilik membacanya.

---

## 1. Prinsip pengumpulan (tidak boleh dilanggar)

1. Hormati `robots.txt` dan ToS. Jika ragu → **jangan ambil**.
2. Jeda antar request minimal 1,5 detik; patuhi `Crawl-delay` / `Retry-After` bila
   lebih besar.
3. User-Agent jujur dan dapat dihubungi (lihat `.env.example` → `SCRAPER_USER_AGENT`).
4. Tidak menembus login, paywall, atau endpoint internal yang tidak terdokumentasi.
5. Tidak menyimpan data pribadi: nama recruiter, email, nomor telepon. Email/telepon
   di deskripsi di-redact saat normalisasi.
6. Simpan respons mentah apa adanya (immutable) untuk audit dan replay.
7. Jika sebuah portal melarang, gunakan alternatif resmi (API/dataset publik) dan
   catat di dokumen ini.

---

## 2. Matriks keputusan

| Sumber | Tipe akses | robots.txt | Ketentuan API / ToS | Status | Catatan |
|--------|-----------|------------|---------------------|--------|---------|
| **Arbeitnow** | API publik `https://www.arbeitnow.com/api/job-board-api` | `User-agent: *` → `Disallow:` (kosong = allow all) | API gratis; minta atribusi + link balik; "please do not abuse" | **DIPAKAI** — sumber pendukung | Fokus Jerman; feed ~7 hari; tanpa industri/gaji; yield peran data 2,7% |
| **RemoteOK** | API publik `https://remoteok.com/api` | `Allow: /`, `Crawl-delay: 1`; AJAX `get_jobs` & `/*?url=` dilarang | Wajib atribusi + link balik (follow, bukan nofollow); jangan menyalahgunakan | **DIPAKAI** — sumber kecil | 100 lowongan terbaru, tanpa paginasi; `?tag=` mengembalikan 0 |
| **Jobicy** | API publik `https://jobicy.com/api/v2/remote-jobs` | `Allow: /` (hanya path akun/checkout yang dilarang) | [Dokumentasi API](https://jobi.cy/apidocs): kredit + link ke sumber, semua tombol lamar ke URL asli; maks. **1 request/detik**; patuhi `Retry-After` | **DIPAKAI** — sumber terbaik untuk gaji & level | Cursor pagination; filter `industry`, `geo`, `tag`; feed data-science hanya ~62 item |
| **Himalayas** | API publik `https://himalayas.app/jobs/api` + `/search` | `Allow: /`; hanya halaman `?page=` yang dilarang | [API terms](https://himalayas.app/terms#api): tautkan ke lowongan Himalayas, gunakan `applicationLink`; dilarang meneruskan listing ke job board lain | **DIPAKAI** — sumber volume utama | 116k lowongan; 20 item/halaman; pencarian `q` relevansinya longgar; tanpa key ada rate limit |
| **Remotive** | API `https://remotive.com/api/remote-jobs` | `Disallow: /api/*` | — | **DITOLAK** | Dilarang eksplisit oleh robots.txt meskipun API terdokumentasi publik |
| **Kalibrr** | HTML + JSON internal | Hanya `Disallow: /root`, `/candidate/profile` | Halaman ToS **tidak dapat dibaca** (JS-only, hanya loader) | **DITUNDA** | Sesuai aturan "jika ragu jangan ambil" (D-016) |
| **Dealls** | HTML | `Allow: /` | ToS belum diverifikasi | **DITUNDA** | Tidak ada waktu membaca ToS; bukan penghalang karena target volume sudah tercapai |
| **Glints** | HTML + endpoint internal | `Disallow: */opportunities/jobs/explore?*`, `/api/glintsTracking/*`, `/api/gt/*` | **ToS manual** | **HOLD** | Listing ber-query dilarang; endpoint GraphQL internal tidak boleh dipakai |
| **JobStreet / SEEK** | HTML + API internal | **Belum diverifikasi** | **ToS manual** | **TIDAK DIPAKAI (otomasi)** | Capture manual historis 75 baris di §10 (sudah dihapus dari dataset final); bukan crawler |
| **LinkedIn** | HTML | — | User Agreement melarang scraping otomatis | **DITOLAK (otomasi)** | Capture manual historis 50 baris di §10 (sudah dihapus dari dataset final); bukan crawler |
| **Indeed** | HTML | — | ToS melarang scraping otomatis | **DITOLAK (otomasi)** | Capture manual historis 25 baris di §10 (sudah dihapus dari dataset final); bukan crawler |
| **Working Nomads** | API publik | `Disallow:` (allow all) | Belum ada dokumentasi resmi yang ditemukan | **BACKLOG** | 37 item; tidak dipakai karena 4 sumber sudah cukup |

### Sumber yang secara eksplisit tidak dipakai
- **LinkedIn, Indeed** — melanggar ToS **untuk otomasi**; capture manual
  terbatas (§10) hanya catatan historis dan sudah dihapus dari dataset final.
- **Remotive** — `robots.txt` melarang `/api/*`.
- **Glints** — sampai ToS dibaca dan disetujui pemilik; tidak ada crawler.
- **Kalibrr, Dealls** — ToS tidak dapat diverifikasi dalam batas waktu Hari 2 (D-016).

---

## 3. Ketersediaan field (hasil profiling nyata)

Sumber: `notebooks/01_profiling.ipynb`, artefak di `docs/profiling/field_completeness.csv`.
Angka = % lowongan unik yang field-nya terisi.

| Field | Arbeitnow | RemoteOK | Jobicy | Himalayas |
|-------|-----------|----------|--------|-----------|
| Judul | 100% | 100% | 100% | 100% |
| Perusahaan | 100% | 100% | 100% | 100% |
| URL lowongan | 100% | 100% | 100% | 100% |
| Deskripsi ≥500 karakter | 100% | 100% | 100% | 99,8% |
| Tanggal posting | 100% | 100% | 100% | 100% |
| Lokasi | 95,7% | 100% | 100% | 100% |
| Gaji (min atau max) | **0%** | **0%*** | **63,6%** | **33,6%** |
| Level seniority | 0% | 0% | 100% | 100% |
| Kategori pekerjaan | 95,7% | 0% | 100% | 100% |
| **Industri perusahaan** | **0%** | **0%** | **0%** | **0%** |

\* RemoteOK hanya 2 lowongan pada snapshot ini, jadi 0% tidak dapat digeneralisasi.

**Implikasi:**
1. Kolom industri **wajib** diisi lewat pemetaan (kamus + aturan + ML/Unknown).
2. Gaji hanya tersedia di Jobicy (63,6%) dan Himalayas (33,6%). Analisis gaji
   harus melaporkan **cakupan** dan memakai **median per mata uang** (D-005).
3. `jobIndustry` (Jobicy) dan `categories` (Himalayas) adalah **kategori
   pekerjaan**, bukan industri perusahaan → tidak boleh dipakai sebagai
   `dim_company.industry_id` (D-017).

---

## 4. Catatan spesifik per sumber

### 4.1 Arbeitnow

- Cakupan geografis: mayoritas **Jerman**, sebagian remote. Bukan sampel global
  yang representatif → wajib dinyatakan sebagai keterbatasan.
- `remote = false` **tidak** berarti onsite → dipetakan ke `Unknown` (D-009).
- Tidak ada field industri maupun gaji. `tags` adalah kategori pekerjaan.
- `created_at` adalah Unix timestamp UTC.
- **Ketentuan API (dikutip dari respons `meta.terms`, 2026-11-25):**
  > "This is a free public API for jobs, please do not abuse. I would appreciate
  > linking back to the site. By using the API, you agree to the terms of service
  > present on Arbeitnow.com"

### 4.2 RemoteOK

- Feed berisi **100 lowongan terbaru** tanpa paginasi; item pertama adalah metadata
  legal (tanpa `id`) dan dilewati adapter.
- Tidak ada filter tag yang berfungsi: `?tag=data-analyst` dan `?tag=data analyst`
  sama-sama mengembalikan 0 lowongan.
- Gaji (bila ada) dalam **USD per tahun**.
- **Ketentuan (dikutip dari item pertama respons):**
  > "Please link back (with follow, and without nofollow!) to the URL on Remote OK
  > and mention Remote OK as a source... If you do not we'll have to suspend API
  > access."

  Konsekuensi: atribusi + link balik wajib ada di README dan dashboard.

### 4.3 Jobicy

- Dokumentasi: <https://jobi.cy/apidocs>. Tanpa API key; fair use **1 request/detik**.
- Paginasi berbasis **cursor** (`nextCursor`), `count` maksimal 100.
- Filter yang tersedia: `count`, `geo`, `industry`, `tag`.
- Hasil uji:
  - `industry=data-science` → 62 lowongan, **33 lolos filter peran** (53%).
  - `geo=apac` + `industry=data-science` → hanya **1** lowongan → filter geo tidak
    layak untuk cakupan global/APAC.
  - `tag=data analyst` dan `tag=business analyst` → pencarian **full-text**, bukan
    filter judul: hasil teratas adalah "Threat Intelligence Specialist" dan
    "Financial Reporting Analyst". Karena itu `tag` **tidak** dipakai untuk
    menambah volume; filter judul tetap di sisi kita.
- **Ketentuan (dari `friendlyNotice` respons):**
  > "Please ensure Jobicy is clearly credited with a direct link to the source, and
  > all application buttons redirect to the original job URL provided in this feed."

  Konsekuensi: kredit + link di README/dashboard; URL lowongan disimpan apa adanya.

### 4.4 Himalayas

- API publik tanpa key; dokumentasi <https://himalayas.app/api>. Dengan key gratis:
  60 request/menit dan 10.000/hari. Tanpa key limit lebih rendah.
- **Maksimal 20 item per halaman**; `limit=100` tetap mengembalikan 20.
- Endpoint pencarian: `/jobs/api/search?q=...&page=N`. `totalCount` dibatasi
  **5.000** untuk query apa pun, dan relevansi longgar (mis. query "data analyst"
  mengembalikan "Licensed Psychologist / Board Certified Behavior Analyst").
  Filter judul di `scraper/filters.py` tetap menjadi penentu akhir.
- Rate limit terasa saat pengambilan beruntun: HTTP 429 dengan `Retry-After: 11`
  muncul beberapa kali dan ditangani otomatis (backoff).
- **Ketentuan API:** tautkan ke lowongan Himalayas (gunakan `applicationLink`),
  jangan meneruskan listing ke job board/aggregator lain. Proyek ini hanya
  analisis agregat, bukan job board → aman.
- `categories`/`parentCategories` = kategori pekerjaan; `seniority` = array;
  `pubDate` = Unix timestamp detik.

### 4.5 Sumber yang ditolak/ditunda

| Sumber | Alasan | Keputusan |
|--------|--------|-----------|
| Remotive | `robots.txt`: `Disallow: /api/*` | Ditolak (D-007) |
| LinkedIn | User Agreement melarang scraping otomatis | Ditolak untuk otomasi; capture manual §10 (historis, sudah dihapus dari dataset final) |
| Indeed | ToS melarang scraping otomatis | Ditolak untuk otomasi; capture manual §10 (historis, sudah dihapus dari dataset final) |
| Glints | Listing ber-query dilarang robots; endpoint internal tanpa ToS review | Hold |
| Kalibrr | Halaman ToS JS-only, tidak terbaca | Ditunda (D-016) |
| Dealls | ToS belum diverifikasi | Ditunda (D-016) |

---

## 5. Hasil pengumpulan nyata — 2026-11-25

Semua run tercatat di `data/raw/_logs/scrape_log.jsonl` (10 run) dan
`raw_scrape_log` di MySQL.

| Sumber | Run | Item diambil | Lolos filter | Unik setelah dedup | Data Analyst |
|--------|----:|-------------:|-------------:|-------------------:|-------------:|
| Himalayas | 6 | 1.040 | 860 | **831** | 290 |
| Arbeitnow | 2 | 6.763 | 182 | **163** | 22 |
| Jobicy | 1 | 62 | 33 | **33** | 5 |
| RemoteOK | 1 | 100 | 2 | **2** | 0 |
| **Total** | **10** | **7.965** | **1.077** | **1.029** | **317** |

**Komposisi peran (unik):** Data Analyst 317 (30,8%), Data Scientist 224,
Business Analyst 196, Data Engineer 165, Analytics Engineer 79,
Business Intelligence Analyst 48.

**Kualitas:**
- 48 baris duplikat portal (query Himalayas berulang / snapshot Arbeitnow berulang)
  digabung berdasarkan `(source, source_job_id)`; baris tidak dihapus dari raw.
- 7 grup duplikat **lintas portal** pada pencocokan persis company + title
  (mis. Monzo di Arbeitnow dan Jobicy) → akan ditandai `is_duplicate`, bukan dihapus.
- Rentang `posted_date`: 2026-09-30 → 2026-11-25. 12,3% lebih tua dari 30 hari
  (semuanya Himalayas) → dilaporkan terpisah, bukan dibuang diam-diam.
- PII: 9 email + 12 telepon teredaksi saat normalisasi; hasil scan ulang = **0**.
- Cakupan gaji keseluruhan: 29,2% (Jobicy 63,6%, Himalayas 33,6%, lainnya 0%).
  9 mata uang, periode dinormalisasi ke `yearly`/`monthly` (CL-002).

### 5.1 Hasil per query Himalayas

| Query | Diambil | Data Analyst | Unik baru | Overlap |
|-------|--------:|-------------:|----------:|--------:|
| data analyst | 312 | 286 | 312 | 0% |
| data engineer | 116 | 2 | 116 | 0% |
| data scientist | 160 | 0 | 160 | 0% |
| business analyst | 144 | 4 | 137 | 4,9% |
| business intelligence analyst | 55 | 6 | 45 | 18,2% |
| analytics engineer | 73 | 4 | 61 | 16,4% |

Query tambahan tetap efisien: overlap tertinggi 18,2%, dan query "data analyst"
saja sudah memberi 286 dari 317 Data Analyst.

**Gerbang volume:** target minimum 800 dan target tambahan 1.000 **terlampaui**
(1.029 unik) → **Rencana B (dataset publik) tidak diaktifkan**.

---

## 6. Kewajiban atribusi (wajib ada di README + dashboard)

| Sumber | Kewajiban |
|--------|-----------|
| Arbeitnow | Link balik ke <https://www.arbeitnow.com> + sebut sebagai sumber |
| RemoteOK | Link balik **follow** + sebut "Remote OK" sebagai sumber |
| Jobicy | Kredit + link langsung ke <https://jobicy.com>; tombol lamar ke URL asli |
| Himalayas | Link ke lowongan di <https://himalayas.app> (gunakan `applicationLink`) |
| Stapply | Sebut "Stapply" + link <https://data.stapply.ai>; lisensi CC0; pertahankan URL lowongan |

Dashboard akan menampilkan satu blok "Sumber data" dengan keempat atribusi ini.
Tidak ada logo portal yang dipakai (RemoteOK melarang penggunaan logo tanpa izin).

---

## 7. Cara memverifikasi ulang

```powershell
# robots.txt
Invoke-WebRequest https://remoteok.com/robots.txt -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest https://jobicy.com/robots.txt -UseBasicParsing | Select-Object -ExpandProperty Content
Invoke-WebRequest https://himalayas.app/robots.txt -UseBasicParsing | Select-Object -ExpandProperty Content

# Uji API satu halaman (tidak menulis file)
.\.venv\Scripts\python.exe -m scraper.run --source jobicy --max-pages 1 --dry-run
.\.venv\Scripts\python.exe -m scraper.run --source himalayas --max-pages 1 --param "q=data analyst" --dry-run
```

Hasil setiap run dicatat di `data/raw/_logs/scrape_log.jsonl`.

---

## 8. Log perubahan dokumen

| Tanggal | Perubahan |
|---------|-----------|
| 2026-11-25 | Versi awal: 8 sumber diperiksa, Arbeitnow dipakai, Remotive ditolak |
| 2026-11-25 | Hari 2: RemoteOK, Jobicy, Himalayas disetujui & dipakai; Kalibrr/Dealls ditunda; hasil profiling 1.029 unik ditambahkan |

---

## 9. Ekspansi historis 2026 — Stapply (Hugging Face)

### 9.1 Mengapa perlu sumber tambahan
API live hanya mengekspos lowongan yang masih aktif atau sangat baru:

| Sumber | Batas historis yang teramati |
|--------|------------------------------|
| Himalayas `/search` | `totalCount` dibatasi 5.000 per query; `pubDate` sampel halaman 1–250 hanya 2026-10-02..2026-11-26 |
| Himalayas `/jobs/api` (browse) | offset 0–5.000 hanya 2026-11-23..2026-11-26 |
| Jobicy | API publik hanya 7 hari terakhir |
| Arbeitnow | feed ~7 hari |
| RemoteOK | 100 lowongan terbaru |
| Jobicy HF `jobicy/remote-jobs` | arsip harian mulai **2026-08-20** (bukan Januari) |
| LinkedIn / Indeed / JobStreet | ToS melarang otomasi; **tidak diambil otomatis**; capture manual historis di §10 (sudah dihapus dari dataset final) |

Sitemap Himalayas berisi 116.352 URL lowongan, tetapi halaman detail diblokir
Cloudflare (HTTP 403) dan `pubDate` dari endpoint satu-lowongan tetap Okt–Nov.
Karena itu, cakupan Jan–Sep 2026 tidak bisa dicapai dari API live.

### 9.2 Sumber yang dipakai
**`stapply/job-postings`** di Hugging Face — snapshot **2026-11-23**, lisensi
**CC0 1.0**.

- 8,5 juta lowongan **terbuka** dari 95 sumber employer-direct: Workday,
  SuccessFactors, SmartRecruiters, iCIMS, Greenhouse, Lever, Ashby, situs karier
  perusahaan, dan job board publik seperti EURES.
- Dataset card menyatakan **tanpa job board besar, tanpa staffing agency, tanpa
  repost**; setiap baris punya URL sumber.
- Field yang dipakai: `title`, `company`, `location`, `country_iso`,
  `is_remote`, `salary_min/max/currency/period`, `employment_type`,
  `department`, `description`, `posted_at`, `url`, `ats_type`.
- Atribusi: sebut Stapply + tautkan <https://data.stapply.ai>; URL lowongan
  dipertahankan.

### 9.3 Cakupan yang diambil
Filter: `posted_at` 2026-01-01..2026-11-26 dan judul yang cocok dengan enam
role family PRD.

| Metrik | Nilai |
|--------|-------|
| Baris sebelum dedup | **25.778** |
| Perusahaan unik | 9.028 |
| Negara | 122 |
| Gaji terisi | 2.537 (9,8%) |
| Data Engineer | 7.756 |
| Business Analyst | 6.601 |
| Data Scientist | 4.991 |
| **Data Analyst** | **4.460** |
| Business Intelligence Analyst | 1.812 |
| Analytics Engineer | 877 |

### 9.4 Bias yang wajib dilaporkan
Stapply adalah **snapshot lowongan yang masih terbuka pada 2026-11-23**, bukan
arsip semua lowongan yang pernah terbit. Bulan lama kurang terwakili karena
hanya lowongan berumur panjang yang bertahan. Distribusi `posted_at`
(Jan 313 → Nov 9.930) **bukan** volume perekrutan dan tidak boleh dipakai untuk
klaim tren.

Penggunaan yang sah:
- peringkat industri **lintas-seksi (cross-sectional)** untuk lowongan Data Analyst yang terbuka;
- komposisi peran dan negara;
- pembanding ketahanan: sampel multi-portal Okt–Nov (1.029) dan subset 30 hari
  terakhir.

### 9.5 Verifikasi
- Dataset: <https://huggingface.co/datasets/stapply/job-postings>
- Lisensi: CC0 1.0 (lihat dataset card)
- Metadata snapshot: `snapshot.json`
- Skrip: `scripts/extract_stapply.py`, `scripts/import_stapply.py`
- Raw Parquet (gitignored): `data/raw/stapply/stapply_data_roles_2026.parquet`

---

## 10. Capture manual terbatas — LinkedIn, Indeed, JobStreet — *historis*

> **Status:** bagian ini dipertahankan sebagai catatan sejarah. Seluruh 150 baris
> manual sudah dihapus dari dataset bersih final (D-034, CL-016). Dataset final
> hanya memuat 5 sumber publik non-manual (Stapply, Himalayas, Arbeitnow,
> Jobicy, Remote OK); jangan memakai angka manual di bagian ini untuk analisis.

### 10.1 Posisi terhadap aturan sumber
LinkedIn, Indeed, dan JobStreet **tetap tidak boleh di-scrape otomatis**.
Yang dilakukan adalah **capture manual** oleh pemilik proyek: membuka halaman
lowongan publik, menyalin field yang relevan, lalu menyimpannya sebagai CSV.
Tidak ada crawler, login, paywall bypass, atau endpoint internal yang dipakai.

### 10.2 Cakupan
| Sumber | Baris | URL asli | Tanggal |
|--------|------:|----------|---------|
| LinkedIn | 50 | ya | bulan-tahun |
| Indeed | 25 | ya | bulan-tahun |
| JobStreet | 75 | **tidak** (tidak dapat disalin) | bulan-tahun |
| **Total** | **150** | | |

### 10.3 Aturan normalisasi
- `posted_date` bulan-tahun → **tanggal 1 bulan tersebut**; ini representasi
  bulan, bukan tanggal presisi.
- JobStreet tanpa URL → placeholder internal `manual:jobstreet_manual:<hash>`;
  tidak ada URL eksternal yang dikarang.
- `source_job_id` kosong → hash deterministik dari judul + perusahaan + waktu
  capture.
- `collected_at` memakai ISO 8601 WIB (`+07:00`).
- PII diredaksi saat import; baris tidak dihapus.

### 10.4 Keterbatasan
- Sampel kecil (150 dari 25.069 posting pada snapshot saat itu) dan **bukan
  sampel acak**.
- Tidak boleh dipakai untuk tren harian atau klaim volume perekrutan.
- Setelah 17 override perusahaan (D-032), **85/150 (56,7%)** teridentifikasi
  industrinya; 65 baris tetap `Other / Unknown` saat itu.
- **Tindak lanjut:** seluruh baris manual dihapus dari dataset final
  (D-034, CL-016), sehingga tidak ada angka manual yang tersisa di Parquet,
  ringkasan, EDA v3, atau dashboard.
