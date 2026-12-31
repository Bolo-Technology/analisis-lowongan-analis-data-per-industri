# Rencana Implementasi — Analisis Lowongan Data Analyst per Industri

> **Dokumen perencanaan historis.** Rencana 7 hari ini dipertahankan sebagai jejak
> proses. Penyerahan final (2026-12-30) memakai **Streamlit + Plotly**
> (`dashboard/app.py`) dan dataset bersih non-manual 24.919 posting; lihat
> [`README.md`](README.md) dan [`PROGRESS.md`](PROGRESS.md) Sesi 7 untuk status
> akhir. Rencana Power BI di dokumen ini sudah dibatalkan (D-033).
>
> Dokumen turunan dari `PRD.md`. PRD tetap menjadi sumber kebenaran tunggal untuk
> definisi pertanyaan, aturan kualitas data, dan larangan. Dokumen ini mengatur
> **urutan eksekusi, milestone, dan keputusan yang sudah disetujui pemilik**.
>
> Dibuat: 2026-11-25 · Target selesai: **2026-12-02 (7 hari)** · Status: **Hari 1 selesai**

---

## 1. Ringkasan

Membangun portofolio data analysis end-to-end dalam 7 hari:

```
scraping (JSON mentah) → MySQL (star schema) → pembersihan + dedup
→ notebook EDA & diagnostik → snapshot Parquet → dashboard Streamlit → deploy
```

**North Star:** industri apa yang paling banyak membuka lowongan Data Analyst?

**Definisi selesai (disetujui pemilik):**
Dashboard ter-deploy + README portofolio + seluruh pertanyaan D1–D5, G1–G4, G6
terjawab dengan angka, visual, dan satu kalimat insight. ML (Tahap 6) **opsional**
dan tidak boleh menggeser milestone lain.

---

## 2. Keputusan yang Sudah Dikunci

| ID | Keputusan | Nilai | Konsekuensi |
|----|-----------|-------|-------------|
| K1 | Strategi sumber data | Hybrid: portal Indonesia + API publik | Volume cepat, tetapi wajib cek bias portal |
| K2 | Fokus geografis | **Global** | Heterogenitas gaji & industri naik; `continent` wajib |
| K3 | Definisi selesai | Dashboard ter-deploy + README; ML opsional | ML hanya target tambahan Hari 7 |
| K4 | Level pemilik | Menengah Python/SQL, pemula statistik | Uji statistik dijelaskan sebelum dieksekusi |
| K5 | Bahasa | Dashboard & README Bahasa Indonesia; catatan belajar Indonesia | `docs/` berbahasa Indonesia |
| K6 | Periode pengumpulan | 5–7 hari + backfill `posted_date` | **Deviasi PRD §3.1**, dicatat di `docs/data_sourcing.md` |
| K7 | Portal | LinkedIn, Indeed, Remotive **ditolak** (ToS/robots) | Lihat `docs/data_sourcing.md` |

Detail alasan tiap keputusan: `docs/decision_log.md`.

---

## 3. Deviasi dari PRD (harus disebut di README)

1. **Periode pengumpulan 5–7 hari**, bukan 4 minggu. Tren D4 memakai `posted_date`
   historis dari portal, bukan observasi berulang. Keterbatasan ini wajib
   dinyatakan di README dan dashboard.
2. **Raw data tidak di-commit penuh** ke git. Alasan: ukuran + potensi PII di
   dalam deskripsi lowongan. Yang di-commit: sampel teredaksi di
   `data/raw/samples/`. Keputusan: D-008.
3. **ML tidak dijanjikan.** Dikerjakan hanya jika Hari 7 masih hijau.

---

## 4. Milestone 7 Hari

Asumsi kapasitas: 1 orang, 7–8 jam/hari, dibantu AI. Total ±50 jam.
**Tidak ada slack besar → cut-line (bagian 8) berlaku mutlak.**

### Hari 1 — Fondasi & keputusan  ✅ SELESAI
| Tugas | Keluaran | Status |
|------|--------|--------|
| T1.1 Scaffold repo §10.8 | folder + `.gitignore` + `requirements` | ✅ |
| T1.2 `docs/data_sourcing.md` | matriks 8 sumber + bukti robots.txt | ✅ |
| T1.3 Taksonomi industri | `mapping/industry_taxonomy.csv` (14 kategori) | ✅ |
| T1.4 Decision Log | `docs/decision_log.md` (D-001…D-010) | ✅ |
| T1.5 Adapter pertama | `scraper/` + adapter Arbeitnow + uji nyata | ✅ |
| — | Perbaikan environment | Python 3.12 + `.venv` (Python 3.15 rusak) | ✅ |

**Gerbang 1:** daftar portal + taksonomi disetujui → lihat laporan akhir Hari 1.

### Hari 2 — Volume data & database ✅ SELESAI
| Tugas | Keluaran | Kriteria terima |
|------|--------|-----------------|
| T2.1 Adapter RemoteOK + Jobicy + Himalayas (portal ID ditunda, D-016) | **4 sumber**, 7.965 item diambil, **1.029 unik** | `raw_scrape_log` lengkap (10 run) ✅ |
| T2.2 `01_profiling.ipynb` | kelengkapan field, role mix, tanggal, gaji, duplikasi, PII | Keputusan G5 berbasis data ✅ |
| T2.3 `sql/schema.sql` + ERD | star schema + bridge + `raw_scrape_log` | PK/FK benar ✅ |
| T2.4 `load.py` idempoten | data masuk MySQL (1.029 baris) | run kedua = 0 insert ✅ |

**Gerbang 2:** ✅ **LULUS** — 1.029 unik (>800 minimum, >1.000 target tambahan); Rencana B tidak diaktifkan.

### Hari 3 — Kualitas data (hari terpadat) — ✅ SELESAI
| Tugas | Keluaran | Status |
|------|--------|--------|
| T3.1 Normalisasi company/title/city/tanggal/gaji | kolom bantu di `pipeline/dataset.py` | ✅ |
| T3.2 Pemetaan industri 4 lapis | `mapping/`, `data/clean/company_industry.csv` | ✅ 355 override, `Unknown` 11,0% |
| T3.3 Dedup + sensitivity 85/90/95 | `pipeline/dedup.py`, `dedup_pairs.csv` | ✅ 70 duplikat; 93/70/54 |
| T3.4 Validasi manual 50 pasang | `docs/validation/` | ✅ precision 0,96 |
| T3.5 `data/clean/*.parquet` + `cleaning_log.md` | `postings.parquet` 1.029 baris | ✅ |

**Gerbang 3:** `Unknown` industri <15% → **11,0% LULUS**; precision dedup ≥0.90 →
**0,96 LULUS**. Deviasi kecil: precision industri 84% (lapisan aturan 72%),
dicatat di CL-010 dan dibahas di README.

### Hari 4 — EDA deskriptif
| Tugas | Keluaran |
|------|--------|
| T4.1 D1–D5 | `notebooks/03_eda.ipynb` + figur PNG |
| T4.2 Cek bias portal (industri × portal) | tabel + interpretasi |
| T4.3 Cross-check 3 angka SQL vs pandas | catatan verifikasi |

**Gerbang 4:** temuan D1–D5 ditinjau.

### Hari 5 — Diagnostik + walking skeleton dashboard
| Tugas | Keluaran |
|------|--------|
| T5.0 Penjelasan singkat chi-square & Cramér's V | markdown di notebook |
| T5.1 Ekstraksi skill (kamus + regex) | `bridge_posting_skill` |
| T5.2 G2/G3 | chi-square + Cramér's V |
| T5.3 G4 | konsentrasi geografis (share + LQ) |
| T5.4 G6 | share top-5 perusahaan + HHI |
| T5.5 G5 (kondisional) | hanya jika ≥300 baris bergaji |
| T5.6 `export_snapshot.py` | Parquet untuk dashboard |
| T5.7 Halaman 1–2 | skeleton dashboard |

**Gerbang 5:** interpretasi diagnostik disetujui; G5 layak/tidak.

### Hari 6 — Dashboard penuh
| Tugas | Keluaran |
|------|--------|
| T6.1 Halaman 3–4 | skill + profil lowongan |
| T6.2 Sidebar filter | tanggal, benua/negara, industri, portal, level, pola kerja, peran |
| T6.3 Polish | judul = insight, palet konsisten, label n, catatan metodologi |
| T6.4 `verify_kpis.py` | 5 angka SQL = pandas = dashboard |

**Gerbang 6:** 5 angka kunci cocok.

### Hari 7 — Rilis
| Tugas | Keluaran |
|------|--------|
| T7.1 Deploy Streamlit Community Cloud | URL publik |
| T7.2 README (ID) | latar belakang, metodologi, temuan, keterbatasan, screenshot |
| T7.3 Smoke test dari clone bersih | satu perintah jalan |
| T7.4 Buffer / ML opsional | M1–M2 jika semua hijau |

---

## 5. Struktur Folder

```
project-root/
├── PRD.md                  # sumber kebenaran
├── PLAN.md                 # dokumen ini
├── PROGRESS.md             # ringkasan progres per sesi
├── README.md               # portofolio (final di Hari 7)
├── requirements.in         # dependensi langsung
├── requirements.txt        # versi terkunci (pip freeze)
├── .env.example
├── data/
│   ├── raw/                # payload API mentah (lokal, tidak di-commit)
│   │   └── samples/        # sampel teredaksi (di-commit)
│   ├── interim/            # normalisasi, kandidat duplikat
│   └── clean/              # data bersih + snapshot dashboard
├── sql/                    # schema.sql, load.sql, query analisis
├── scraper/                # adapter per sumber
├── notebooks/              # 01_profiling … 05_ml
├── dashboard/              # aplikasi Streamlit
├── mapping/                # taksonomi & kamus perusahaan→industri
└── docs/                   # data_sourcing, cleaning_log, decision_log, figures, ERD
```

---

## 6. Arsitektur Data

```
[Sumber] --fetch--> data/raw/<source>/<date>/<run_id>/payload_page###.json  (immutable)
                         │
                         ├── meta.json (url, status, sha256, durasi)
                         │
                   normalize + redact PII + filter peran
                         │
              data/interim/<source>/<date>/postings_<run_id>.jsonl
                         │  (+ rejected.jsonl untuk audit)
                   load.py (idempoten)
                         │
                   MySQL star schema
                         │
             pembersihan + dedup + pemetaan industri
                         │
                 data/clean/*.parquet
                         │
             export_snapshot.py → dashboard_snapshot.parquet
                         │
                   Streamlit (baca Parquet, bukan MySQL)
```

**Aturan:** dashboard tidak pernah membaca MySQL; dashboard tidak pernah
menghitung ulang dari data mentah.

---

## 7. Aturan Kualitas yang Dipegang

| Topik | Aturan |
|-------|--------|
| Raw data | Tidak pernah diubah. Normalisasi hanya menghasilkan file turunan. |
| PII | Email/telepon di deskripsi di-redact saat normalisasi. Tidak ada nama recruiter. |
| Dedup | Jangan hapus baris; isi `dedup_group_id` + `is_duplicate`. Analisis memakai `is_duplicate = FALSE`. |
| Industri | Taksonomi 14 kategori + `industry_source` + `industry_raw`. Tidak menebak tanpa jejak. |
| Gaji | Median, bukan mean. Tidak menjumlahkan lintas mata uang. |
| Statistik | Laporkan ukuran efek (Cramér's V), bukan hanya p-value. Sebut asosiasi, bukan kausal. |
| Visual | Setiap grafik menyebut `n`; kategori `n < 10` ditandai atau disembunyikan. |
| Verifikasi | Angka kunci dihitung dua cara (SQL + pandas) dan dibandingkan. |

---

## 8. Cut-Line (wajib dipatuhi)

| Kondisi | Tindakan |
|---------|----------|
| Akhir Hari 2 < 800 baris raw | Aktifkan Rencana B dataset publik pada hari itu juga |
| Hari 3 `Unknown` industri > 25% | Perkecil taksonomi ke 10 grup, perluas `Other`, dokumentasikan |
| Hari 5 molor | Buang G5, gabung Halaman 4 ke Halaman 1 |
| Hari 6 filter bermasalah | Rilis 3 filter inti (tanggal, industri, portal) |
| ML | Hanya Hari 7 sore; tidak pernah menggeser milestone lain |
| Sumber diblokir | Ganti adapter; jangan debug >4 jam per portal |

---

## 9. Analisis Kesulitan & Solusi

Diurutkan berdasarkan risiko terhadap keberhasilan proyek.

### 9.1 Legalitas & reliabilitas sumber data — risiko tertinggi
**Masalah:** LinkedIn & Indeed melarang scraping; Remotive memblokir `/api/*` di
robots.txt. Satu sumber menjadi tulang punggung lalu diblokir = jadwal runtuh.

**Solusi:** matriks keputusan sebelum coding (selesai Hari 1); adapter pattern
(`BaseSource`) sehingga ganti sumber ±1 jam; hard stop 4 jam per portal; simpan
payload mentah untuk replay; Rencana B dataset publik yang ditandai eksplisit.

**Bukti Hari 1:** Remotive ditolak karena `Disallow: /api/*`; Arbeitnow diterima
karena robots `Allow: /` dan API publik tanpa key.

### 9.2 Pemetaan industri — paling menentukan validitas North Star
**Masalah:** hampir tidak ada portal yang memberi label industri perusahaan;
label tidak konsisten; target `Unknown` <15%.

**Solusi 4 lapis:**
1. Label industri dari portal (jika ada)
2. Kamus perusahaan → industri (~150 perusahaan teratas, Prinsip Pareto)
3. Aturan kata kunci pada deskripsi (dengan skor & prioritas)
4. ML / `Unknown`

Setiap baris menyimpan `industry_source` + `industry_confidence`. Kurva Pareto
cakupan kamus dijadikan bukti kerja, bukan sekadar proses internal.

### 9.3 Deduplikasi lintas portal
**Masalah:** over-merge (dua posisi sah dianggap satu) dan under-merge
(jumlah menggelembung) sama-sama merusak angka utama.

**Solusi:** blocking `company_norm + city + posted_date ±14 hari` → skor
`0.5·title + 0.3·company + 0.2·description` → ambang 90 (duplikat) dan 80–90
(review manual) → sensitivity analysis pada 85/90/95 → validasi 50 pasang.

### 9.4 Bias portal (khusus fokus Global)
**Masalah:** API publik condong tech & remote. "Technology dominan" bisa menjadi
artefak sumber data.

**Solusi:** tabel silang industri × portal; share remote per portal; filter portal
di dashboard; nyatakan sebagai keterbatasan di README.

### 9.5 Gaji multi-mata uang
**Masalah:** dilarang dijumlahkan; data kemungkinan <300 baris.

**Solusi:** simpan mata uang asli; analisis per mata uang dengan median;
`salary_usd_est` hanya untuk grafik pelengkap dengan satu tanggal kurs yang
dicatat; G5 boleh dinyatakan tidak layak.

### 9.6 Ekstraksi skill
**Masalah:** teks bebas, alias, dan false positive ("excellent" mengandung "Excel").

**Solusi:** kamus alias + regex word-boundary + negative lookahead; simpan snippet
untuk audit; laporkan coverage; spot-check 30 lowongan.

### 9.7 Konsistensi angka & deployment
**Masalah:** MySQL lokal tidak dapat diakses Streamlit Cloud; angka mudah berbeda
antara notebook, SQL, dan dashboard.

**Solusi:** satu snapshot Parquet dari satu skrip; `verify_kpis.py` membandingkan
5 angka kunci; versi library dikunci di `requirements.txt`.

### 9.8 Kompresi waktu
**Solusi:** walking skeleton, timebox, cut-line, keputusan ireversibel di-front-load
Hari 1, ML di luar critical path, `PROGRESS.md` di akhir setiap sesi.

---

## 10. Verifikasi & Kriteria Sukses

- [ ] ≥1.000 lowongan unik, ≥3 sumber, `Unknown` industri <15%
- [ ] `schema.sql` + ERD + loader idempoten
- [ ] Dedup tervalidasi 50 pasang, precision dilaporkan
- [ ] D1–D5, G1–G4, G6: angka + visual + 1 kalimat insight + n
- [ ] Dashboard 4 halaman, filter berfungsi, 5 angka = SQL
- [ ] Deploy publik + README (metodologi, temuan, keterbatasan, screenshot)
- [ ] Clone bersih → `pip install -r requirements.txt` → `streamlit run dashboard/app.py`
- [ ] `PROGRESS.md` dan `docs/cleaning_log.md` lengkap

---

## 11. Konvensi Kerja

1. Gerbang persetujuan bersifat **async**: laporan singkat di akhir hari, lanjut
   besok pagi setelah koreksi (bukan menunggu berhari-hari).
2. Setiap keputusan ireversibel masuk `docs/decision_log.md` sebelum dieksekusi.
3. Setiap angka yang masuk dashboard harus bisa dilacak ke query/notebook.
4. Akhir sesi: perbarui `PROGRESS.md` (selesai, keputusan, langkah berikut).
5. Jangan mencetak DataFrame penuh; gunakan `.head()`, `.info()`, agregasi.
