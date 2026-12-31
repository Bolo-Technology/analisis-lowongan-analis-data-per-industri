# Catatan Keputusan

> Setiap keputusan ireversibel atau yang memengaruhi angka utama dicatat di sini
> **sebelum** dieksekusi (PRD §10.4). Pemilik proyek menyetujui ringkasan rencana
> pada 2026-11-25. Keputusan penyerahan final (D-033–D-035) ditambahkan pada
> 2026-12-30.
>
> **Catatan historis:** angka pada D-001–D-032 mencerminkan snapshot saat
> keputusan dibuat. Data manual (150 baris) kemudian dihapus dari dataset bersih
> final (D-034); angka final ada di `README.md`, `data/clean/summary.json`, dan
> dashboard.

| ID | Tanggal | Keputusan | Alasan | Dampak / Catatan |
|----|---------|-----------|--------|------------------|
| D-001 | 2026-11-25 | Periode pengumpulan **5–7 hari**, bukan 4 minggu | Target selesai 1 minggu dari pemilik | Deviasi PRD §3.1; tren D4 memakai `posted_date` historis; wajib disebut di README |
| D-002 | 2026-11-25 | Fokus geografis **global** | Pilihan pemilik | `dim_location.continent` wajib; heterogenitas gaji naik; cek bias portal wajib |
| D-003 | 2026-11-25 | Taksonomi industri **14 kategori** (`mapping/industry_taxonomy.csv`) | Cukup rinci untuk D1/G1, cukup kecil untuk dipetakan manual | Boleh menyusut ke 10 grup jika `Unknown` >25% |
| D-004 | 2026-11-25 | Dedup: ambang fuzzy **90**, review **80–90**, jendela **±14 hari** | Standar wajar untuk judul lowongan; sensitivity analysis akan dijalankan | Keputusan final setelah validasi 50 pasang |
| D-005 | 2026-11-25 | Gaji dianalisis **per mata uang** dengan **median**; `salary_usd_est` hanya pelengkap | Menjumlahkan lintas mata uang menyesatkan | Kurs + tanggal kurs wajib dicatat; G5 kondisional |
| D-006 | 2026-11-25 | ML (Tahap 6) **di luar critical path** | Waktu 7 hari; ML opsional menurut PRD | Hanya dikerjakan Hari 7 jika semua milestone hijau |
| D-007 | 2026-11-25 | **Remotive ditolak** sebagai sumber | `robots.txt`: `Disallow: /api/*` | Gunakan sumber lain; dicatat di `data_sourcing.md` |
| D-008 | 2026-11-25 | Raw payload **tidak di-commit**; hanya sampel teredaksi di `data/raw/samples/` | Ukuran repo + potensi PII di deskripsi | Deviasi dari deliverable §6 butir 1; alasan didokumentasikan di README |
| D-009 | 2026-11-25 | Arbeitnow `remote = false` → `work_mode = Unknown` | Data tidak membuktikan onsite | Menghindari bias sistematis pada G3 |
| D-010 | 2026-11-25 | Environment memakai **Python 3.12.10 + `.venv`** | Python 3.15 di mesin tidak punya standard library/pip | Semua perintah memakai `.\.venv\Scripts\python.exe` |
| D-011 | 2026-11-25 | Sumber pertama: **Arbeitnow** | robots `Allow: /`, API publik tanpa key, field cukup | Adapter pattern agar sumber berikutnya cepat |
| D-012 | 2026-11-25 | Redaksi email/telepon dilakukan pada lapisan **normalisasi**, bukan raw | Raw harus tetap immutable untuk audit | `description_text` bersih; raw lokal terpisah |
| D-013 | 2026-11-25 | **RemoteOK dipakai** | robots `Allow: /`; feed publik; atribusi jelas | Hanya 100 lowongan tanpa paginasi → kontribusi kecil; wajib link balik follow |
| D-014 | 2026-11-25 | **Jobicy dipakai** sebagai sumber utama gaji/level | Dokumentasi API eksplisit; 1 req/detik; cursor; kredit + link | 62 item untuk `industry=data-science`; `tag` full-text tidak dipakai |
| D-015 | 2026-11-25 | **Himalayas dipakai** sebagai sumber volume utama | API publik tanpa key; 116k lowongan; atribusi jelas | 20 item/halaman; relevansi longgar → filter judul tetap wajib |
| D-016 | 2026-11-25 | **Kalibrr & Dealls ditunda** | ToS Kalibrr tidak terbaca (JS-only); ToS Dealls belum diverifikasi | Target volume sudah tercapai tanpa portal Indonesia |
| D-017 | 2026-11-25 | `jobIndustry` (Jobicy) & `categories` (Himalayas) **bukan** industri perusahaan | Keduanya kategori pekerjaan | Tidak boleh mengisi `dim_company.industry_id`; industri tetap hasil pemetaan |
| D-018 | 2026-11-25 | MySQL **portable 8.4.9** di `.tools/`, port **3307** | Installer MSI butuh elevasi + konfigurasi instance; sempat tertahan, lalu selesai tetapi tidak mendaftarkan service | `.tools/` gitignored; `.env` menunjuk 127.0.0.1:3307; MySQL standar 3306 tetap didukung |
| D-019 | 2026-11-25 | Himalayas diambil lewat **6 query kata kunci** (bukan hanya "data analyst") | Relevansi longgar + `totalCount` dibatasi 5.000 | Overlap antar-query 0–18,2%; query utama saja memberi 286/317 Data Analyst |
| D-020 | 2026-11-25 | Dedup lintas portal tahap awal: **persis** pada company + title ternormalisasi | Konservatif; fuzzy matching belum divalidasi | 7 grup lintas portal; ini **batas bawah** duplikasi; fuzzy menyusul (D-004) |
| D-021 | 2026-11-25 | Periode gaji dinormalisasi (`annual`/`yearly` → `yearly`, dst.) dan hanya diisi bila ada nilai gaji | Label portal tidak konsisten (annual vs yearly; period terisi meski gaji kosong) | 288 `yearly`, 12 `monthly`; 729 tanpa gaji |
| D-022 | 2026-11-25 | **Gerbang G2 LULUS** — lanjut Hari 3, **Rencana B tidak diaktifkan** | 1.029 lowongan unik (target 800; target tambahan 1.000) | 317 Data Analyst; bias portal wajib dilaporkan (D-002) |
| D-023 | 2026-11-25 | Pemetaan industri **4 lapis**: override manual → aturan nama → skor kata kunci (lead 800 char bobot 2, body bobot 1) → `Other / Unknown`; ambang skor 3,0 dan margin 0,25 | Konservatif: lebih baik `Unknown` daripada salah industri | `Unknown` 11,0% (Gerbang 3 <15% LULUS); precision 84% (lapisan aturan 72%) |
| D-024 | 2026-11-25 | Industri ditetapkan **per perusahaan** (skor dijumlahkan lintas posting), bukan per posting | `dim_company.industry_id` tunggal; mencegah satu perusahaan muncul di dua industri | 728 perusahaan; 355 entri override manual |
| D-025 | 2026-11-25 | Dedup final: kunci eksak **company + title**, fuzzy 90, jendela ±14 hari, plus guard level/req-id | Validasi 50 pasangan memberi precision 96% | 70 baris ditandai duplikat (tidak dihapus); sensitivity 85/90/95 dicatat |
| D-026 | 2026-11-25 | Lokasi diparse dengan **kamus deterministik** (164 negara, 90 kota) + aturan multi-negara | Data lokasi sangat heterogen; kamus dapat diaudit dan diuji | `Unknown` 0,7%; 92 baris multi-negara |
| D-027 | 2026-11-25 | **Gerbang G3 LULUS** — lanjut Hari 4 | `Unknown` 11,0% (<15%) dan precision dedup 0,96 (≥0,90) | O-005 ditutup; O-008 tetap: laporkan semua vs 14 hari terakhir |
| D-028 | 2026-11-26 | **Stapply (`stapply/job-postings`, CC0) dipakai** untuk ekspansi 2026 | API live hanya Okt–Nov; Jobicy HF mulai 20 Agu; Stapply menyediakan lowongan employer-direct Jan–Nov tanpa melanggar ToS | Snapshot 2026-11-23; 25.778 baris data-role; bias kelangsungan data (survivorship) wajib dilaporkan |
| D-029 | 2026-11-26 | Dedup fuzzy untuk snapshot besar memakai **blok prefix perusahaan 8 karakter** | O(n²) pada 25 ribu baris tidak layak; prefix menangkap varian nama seperti Artefact/Artefactjobs | Diuji pada 1.029 baris: 70/70 duplikat sama dengan mode penuh; 3 pasangan lintas nama tetap tertangkap |
| D-030 | 2026-11-26 | Distribusi bulanan Stapply **bukan** tren perekrutan | Snapshot hanya berisi lowongan yang masih terbuka; bulan lama kurang terwakili | Dashboard wajib memberi label "masih terbuka pada 2026-11-23"; tren memakai sampel multi-portal atau subset 30 hari |
| D-031 | 2026-11-29 | Ekspansi Stapply menaikkan `Unknown` industri ke **17,64%** (>15%, <25%) dan taksonomi 14 kategori **tetap dipertahankan** | Menyusutkan taksonomi hanya untuk mengejar gerbang akan mengorbankan granularitas; deviasi lebih jujur dilaporkan daripada menutupi | Gerbang 3 tidak lagi LULUS ketat; 4.421/25.069 `Other / Unknown` **pada snapshot saat itu**; angka final setelah data manual dihapus: 4.356/24.919 = **17,48%** (D-034) |
| D-032 | 2026-11-29 | **Override manual 17 perusahaan** untuk sampel manual (LinkedIn/Indeed/JobStreet) | Banyak perusahaan manual dapat diidentifikasi dari nama; override dapat diaudit dan lebih jujur daripada membuang 50 baris `Unknown` agar terlihat >50% | **Historis:** data manual teridentifikasi 67→85/150 (44,7%→56,7%); 20 baris berubah global; `Unknown` keseluruhan 17,72%→17,64%; 64 unit test lolos. Data manual kemudian dihapus (D-034) |
| D-033 | 2026-12-30 | Dashboard publik final memakai **Streamlit + Plotly** yang membaca `data/clean/postings.parquet` langsung, **bukan Power BI** | Permintaan pemilik; lebih mudah dipahami recruiter, bisa dijalankan lokal dan dideploy gratis di Streamlit Community Cloud tanpa MySQL | Menggantikan rencana Power BI; `.pbix`, `powerbi_export/`, dan `scripts/export_powerbi.py` dihapus; implementasi di `dashboard/app.py` + `dashboard/data.py`; 13 unit test dashboard ditambahkan |
| D-034 | 2026-12-30 | **Seluruh data manual dihapus dari dataset bersih final** (150 baris LinkedIn/Indeed/JobStreet) dan pipeline dijalankan ulang | Dataset final hanya berisi sumber publik non-manual; sampel manual kecil dan non-acak tidak boleh tercampur dalam peringkat | Angka final: 24.919 lowongan, 9.057 perusahaan, 21.255 unik, 3.664 flag duplikat, 4.822 Analis Data, `Other / Unknown` 4.356 (17,48%), 5 sumber. Dokumentasi manual (D-032, CL-014, CL-015, `data_sourcing.md` §10) dipertahankan sebagai sejarah |
| D-035 | 2026-12-30 | **Pembersihan repo final untuk penyerahan**: hapus artefak usang, sinkronkan angka di seluruh dokumen, tambah lisensi MIT dan pratinjau dashboard | Repo siap ditinjau perekrut/manajer perekrutan serta konsisten dengan README | Dihapus: `dashboard1.pbix`, `powerbi_export/`, `scripts/export_powerbi.py`, `scripts/import_manual.py`, `add_overrides.py`, `test scrap manual linkedin.txt`, `eda_report.json`, `eda_comparison.json`, `summary_before_*.json`; README, EDA v3, catatan pembersihan, dan PROGRESS disegarkan; 77 tes lolos (64 lama + 13 dashboard); commit lokal dibuat, push menunggu remote GitHub pemilik |

---

## Keputusan yang masih terbuka

| ID | Pertanyaan | Dibutuhkan sebelum | Status |
|----|-----------|--------------------|--------|
| O-001 | Portal Indonesia mana yang ToS-nya disetujui? | Hari 2 pagi | **Selesai** — tidak ada; D-016 |
| O-002 | Apakah `git` dipasang dan repo diinisialisasi? | Hari 2 | **Selesai** — Git 2.56.1 + repo lokal |
| O-003 | G5 (gaji) layak dianalisis? | Hari 5 | **Ditutup** — tidak; cakupan 11,29% dan mata uang beragam, gaji hanya dipakai sebagai cek kualitas data |
| O-004 | ML dikerjakan? | Hari 7 | **Ditutup** — tidak dikerjakan (D-006) |
| O-005 | Berapa cakupan pemetaan industri yang dapat diterima? | Hari 3 | **Selesai** — `Unknown` 11,0% (D-023/D-027), lalu 17,48% pada snapshot final (D-031/D-034) |
| O-006 | Apakah Business Analyst masuk analisis utama atau tetap pembanding? | Hari 3 | **Ditutup** — tetap role family pembanding; fokus utama Data Analyst |
| O-007 | Sumber kurs & tanggal kurs untuk `salary_usd_est`? | Hari 5 | **Ditutup** — tidak dipakai karena analisis gaji dikecualikan |
| O-008 | Bagaimana menangani 12,3% lowongan >30 hari? | Hari 3 | **Ditutup** — baris dipertahankan dan dilaporkan; duplikat ditandai, bukan dihapus |
