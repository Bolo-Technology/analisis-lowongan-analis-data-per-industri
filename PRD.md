# PRD: Analisis Lowongan Data Analyst berdasarkan Industri Perusahaan

> **Dokumen perencanaan historis.** PRD ini mencatat cakupan dan aturan awal proyek.
> Implementasi final (2026-12-30) memakai **Streamlit + Plotly** yang membaca
> `data/clean/postings.parquet` (bukan Power BI, dashboard tidak query MySQL) dan
> dataset bersih **non-manual** 24.919 posting. Untuk angka final, keputusan
> terkunci, dan cara menjalankan proyek, lihat [`README.md`](README.md),
> [`docs/decision_log.md`](docs/decision_log.md) (D-033–D-035), dan
> [`docs/cleaning_log.md`](docs/cleaning_log.md) (CL-016–CL-017).
>
> Versi 1.0 | Pemilik: Junior Data Analyst | Status: historis — rencana awal
> Dokumen ini adalah **sumber kebenaran tunggal** proyek. Jika instruksi chat bertentangan dengan dokumen ini, AI harus bertanya dulu sebelum bertindak.

---

## 1. Ringkasan

Proyek portofolio untuk personal branding sebagai data analyst. Data lowongan kerja dikumpulkan dari beberapa job portal, disimpan di database MySQL, dianalisis dengan Python, lalu disajikan lewat dashboard interaktif.

**Pertanyaan utama (North Star):**
> Lowongan Data Analyst banyak dibutuhkan oleh perusahaan yang bergerak di bidang (industri) apa?

**Jenis analisis:** deskriptif (apa yang terjadi) + diagnostik (mengapa industri tertentu banyak membuka lowongan).

**Audiens hasil akhir:** perekrut, manajer perekrutan, dan sesama praktisi data yang menilai portofolio. Dashboard harus mudah dipahami dalam waktu kurang dari 2 menit tanpa penjelasan lisan.

**Tujuan belajar (sama pentingnya dengan hasil):** pemilik proyek ingin *belajar sambil mengerjakan*. Setiap tahap harus meningkatkan kemampuan logika analitis, bukan sekadar menghasilkan keluaran. Lihat bagian 10.

---

## 2. Pertanyaan Analisis

Setiap pertanyaan harus punya jawaban berupa angka + visual + satu kalimat insight.

### 2.1 Deskriptif (apa yang terjadi)
| ID | Pertanyaan |
|----|-----------|
| D1 | Industri apa yang memiliki jumlah lowongan Data Analyst terbanyak? (Top-N dan persentase) |
| D2 | Bagaimana distribusi lowongan per negara, kota, dan benua? |
| D3 | Bagaimana distribusi lowongan per job portal? |
| D4 | Bagaimana tren jumlah lowongan per minggu/bulan selama periode pengumpulan? |
| D5 | Bagaimana komposisi level (junior/mid/senior) dan pola kerja (WFO/hybrid/remote) per industri? |

### 2.2 Diagnostik (mengapa)
| ID | Pertanyaan |
|----|-----------|
| G1 | Skill apa (SQL, Python, Excel, Tableau, Power BI, dll.) yang paling sering diminta, dan apakah berbeda antar industri? |
| G2 | Apakah ada hubungan antara industri dan level pengalaman yang dicari (misal: Tech lebih banyak mencari mid/senior)? |
| G3 | Apakah ada hubungan antara industri dan pola kerja (remote/hybrid/onsite)? |
| G4 | Apakah industri tertentu lebih dominan di negara/kota tertentu? (konsentrasi geografis) |
| G5 | Jika data gaji cukup tersedia: apakah industri mempengaruhi rentang gaji, setelah memperhitungkan level dan lokasi? |
| G6 | Apakah industri yang dominan didorong oleh beberapa perusahaan besar yang membuka banyak lowongan, atau tersebar merata? (cek konsentrasi per perusahaan) |

> Catatan analytical logic: G6 penting karena satu perusahaan besar dengan 50 lowongan dapat membuat satu industri tampak "dominan" padahal permintaannya sempit. Selalu laporkan jumlah lowongan **dan** jumlah perusahaan unik.

### 2.3 Opsional (Modelling / ML)
Dikerjakan hanya jika tahap 1-5 selesai. Tujuan: menunjukkan kemampuan ML yang relevan, bukan menambah kompleksitas tanpa alasan.
- M1: Klasifikasi industri dari teks deskripsi pekerjaan (TF-IDF + Logistic Regression), berguna untuk merapikan lowongan yang industrinya kosong/tidak jelas.
- M2: Clustering skill (misal: K-Means / co-occurrence) untuk menemukan "paket skill" yang sering muncul bersamaan.
- M3: Prediksi gaji, **hanya** jika minimal sekitar 300 lowongan memiliki data gaji.

---

## 3. Data

### 3.1 Sumber & pengumpulan
- Belum ada data. Data dikumpulkan lewat scraping dari beberapa job portal, disimpan sebagai **JSON mentah**, lalu dimuat ke MySQL.
- Kandidat portal (usulan): LinkedIn, JobStreet, Glints, Kalibrr, Indeed. Pilih minimal 3.
- **Syarat sebelum scraping (wajib):**
  1. Baca Ketentuan Layanan dan `robots.txt` tiap portal. Beberapa portal (misal LinkedIn) melarang scraping otomatis. Catat hasilnya di `docs/data_sourcing.md`.
  2. Jika scraping dilarang, gunakan alternatif: API resmi, dataset publik (Kaggle/GitHub), atau pengumpulan manual terbatas. Alternatif ini tetap valid untuk portofolio.
  3. Terapkan jeda antar request (rate limit), identifikasi User-Agent yang jujur, jangan menembus login/paywall.
  4. **Jangan** menyimpan data pribadi (nama recruiter, email, nomor telepon). Hanya data lowongan dan perusahaan.
- **Target volume (usulan, bisa diubah):** minimal 1.000 lowongan unik setelah deduplikasi, dari minimal 3 portal, periode pengumpulan minimal 4 minggu.

### 3.2 Cakupan data
- **Termasuk cakupan:** lowongan berjudul Data Analyst dan peran data yang berdekatan untuk pembanding: Data Engineer, Data Scientist, Business Intelligence Analyst, Business Analyst (berorientasi data), Analytics Engineer.
- **Di luar cakupan:** lowongan di luar bidang data.
- Fokus analisis utama: **Data Analyst**. Peran lain dipakai sebagai pembanding. *(Lihat Open Question Q1.)*

### 3.3 Rekomendasi desain database

Rancangan awal Anda sudah tepat secara arah (memisahkan tabel referensi), tetapi ada tiga perbaikan penting:

1. **Tabel utama tidak boleh memakai semua kolom sebagai Primary Key.** Gunakan satu `posting_id` (auto increment) sebagai PK, dan kolom lain sebagai Foreign Key atau atribut biasa. Kolom `Date` tidak cukup sebagai pembeda lowongan.
2. **`Site` (WFO/WFA) sebaiknya dipindah dari tabel Company ke tabel lowongan**, karena pola kerja adalah atribut *lowongan*, bukan atribut perusahaan. Perusahaan yang sama bisa membuka lowongan remote dan onsite sekaligus.
3. **Tambahkan kolom untuk deduplikasi dan audit**, sebab risiko utama Anda adalah lowongan yang sama muncul di dua portal.

#### Skema yang direkomendasikan (star-schema sederhana)

**Tabel fakta: `fact_job_posting`**
| Kolom | Tipe | Keterangan |
|-------|------|-----------|
| posting_id | INT PK AI | ID unik per baris hasil scraping |
| role_id | FK | Ke `dim_role` |
| portal_id | FK | Ke `dim_portal` |
| company_id | FK | Ke `dim_company` |
| location_id | FK | Ke `dim_location` (negara + kota) |
| work_mode_id | FK | Remote / Hybrid / Onsite / Unknown |
| seniority_id | FK | Intern / Junior / Mid / Senior / Unknown |
| job_title_raw | VARCHAR | Judul asli dari portal (tidak diubah) |
| job_url | VARCHAR | Tautan lowongan (membantu audit dan dedup) |
| external_job_id | VARCHAR | ID lowongan dari portal, jika ada |
| posted_date | DATE | Tanggal lowongan dipasang |
| scraped_at | DATETIME | Waktu data diambil |
| salary_min / salary_max | DECIMAL NULL | Dalam mata uang asli |
| salary_currency | CHAR(3) NULL | IDR, USD, dst. |
| description_text | TEXT | Deskripsi lengkap, untuk ekstraksi skill dan ML |
| dedup_key | VARCHAR | Kunci hasil normalisasi (lihat 4.2) |
| dedup_group_id | INT NULL | Mengelompokkan lowongan yang sama lintas portal |
| is_duplicate | BOOLEAN | TRUE jika bukan baris "utama" dalam grupnya |

**Tabel dimensi**
| Tabel | Kolom |
|-------|-------|
| `dim_role` | role_id PK, role_name, role_family |
| `dim_portal` | portal_id PK, portal_name, base_url |
| `dim_company` | company_id PK, company_name, company_name_normalized, industry_id FK, company_size NULL |
| `dim_industry` | industry_id PK, industry_name, industry_group (kategori induk) |
| `dim_location` | location_id PK, city, country, continent |
| `dim_work_mode` | work_mode_id PK, work_mode_name |
| `dim_seniority` | seniority_id PK, seniority_name |

**Tabel tambahan untuk skill (many-to-many)**
| Tabel | Kolom |
|-------|-------|
| `dim_skill` | skill_id PK, skill_name, skill_category (bahasa pemrograman / BI tool / database / soft skill) |
| `bridge_posting_skill` | posting_id FK, skill_id FK |

> Alasan: satu lowongan punya banyak skill. Tabel jembatan ini membuat pertanyaan G1 bisa dijawab dengan SQL `JOIN` sederhana dan memberi bahan latihan SQL yang bagus.

**Tabel pendukung proses (opsional tapi disarankan)**
- `raw_scrape_log`: portal, waktu scraping, jumlah baris, status. Berguna untuk reproduksibilitas dan menjelaskan metodologi di portofolio.

#### Kenapa industri dibuat tabel terpisah (`dim_industry`)?
Label industri dari portal sering tidak konsisten ("IT Services", "Technology", "Software" untuk hal yang mirip). Buat **taksonomi standar 12-15 kategori** (contoh: Technology, Finance & Banking, E-commerce & Retail, FMCG / F&B, Healthcare, Telecommunications, Consulting, Manufacturing, Logistics, Education, Government, Energy & Mining, Media & Entertainment, Other). Simpan juga label asli dari portal sebagai `industry_raw` agar proses pemetaan bisa diaudit.

---

## 4. Aturan Kualitas Data

### 4.1 Prinsip umum
- Data mentah (JSON) **tidak pernah diubah atau ditimpa**. Semua pembersihan dilakukan pada salinan atau tabel hasil turunan.
- Setiap keputusan pembersihan dicatat di `docs/cleaning_log.md`: apa masalahnya, berapa baris terdampak, apa keputusannya, dan alasannya.

### 4.2 Deduplikasi lintas portal (risiko utama)
Masalah: lowongan yang sama muncul di lebih dari satu portal sehingga jumlah lowongan menggelembung dan memengaruhi D1.

Pendekatan bertingkat (jalankan berurutan, validasi manual pada sampel):
1. **Normalisasi**: huruf kecil, hapus tanda baca, hapus akhiran umum nama perusahaan (PT, Tbk, Inc, Ltd), samakan variasi judul ("Sr." menjadi "Senior").
2. **Exact match**: kunci `company_normalized + title_normalized + city`. Cocok = kandidat duplikat.
3. **Fuzzy match**: kemiripan judul dan perusahaan (misal `rapidfuzz`, ambang awal 90) pada pasangan dengan perusahaan dan kota yang sama dan tanggal berdekatan (usulan jendela 14 hari).
4. **Kemiripan deskripsi** (TF-IDF cosine similarity) untuk kasus ambigu.
5. **Validasi manual**: periksa minimal 50 pasangan acak (campuran yang dinilai duplikat dan bukan) dan laporkan precision sederhana.

Keputusan penanganan: **jangan menghapus** baris duplikat. Beri `dedup_group_id` dan `is_duplicate = TRUE`, pertahankan satu baris utama per grup (aturan prioritas: portal dengan data paling lengkap). Semua analisis utama memakai baris `is_duplicate = FALSE`.

Perlu dibedakan juga: perusahaan yang memang membuka **beberapa posisi sah** dengan judul sama di kota berbeda bukan duplikat.

### 4.3 Kualitas lainnya
| Masalah | Penanganan default | Perlu konfirmasi pemilik? |
|---------|-------------------|--------------------------|
| Missing industri perusahaan | Pemetaan manual/semi-otomatis ke taksonomi; sisanya `Unknown` (jangan dihapus) | Ya, jika `Unknown` melebihi 15% |
| Missing gaji | Biarkan NULL; analisis gaji hanya pada subset yang punya data | Tidak |
| Format tanggal beragam ("3 hari lalu") | Konversi relatif ke tanggal absolut berdasarkan `scraped_at` | Tidak |
| Mata uang berbeda | Jangan dijumlahkan langsung; analisis per mata uang atau konversi dengan kurs yang dicatat tanggalnya | Ya |
| Judul tidak relevan (bukan data) | Filter dengan aturan kata kunci, simpan daftar yang dibuang untuk audit | Ya, untuk kasus ambigu |
| Outlier gaji | Tandai (IQR), **jangan dihapus otomatis** | Ya |
| Nama perusahaan tidak konsisten | Normalisasi + tabel `dim_company` | Tidak |

---

## 5. Metode & Teknologi

| Lapisan | Alat | Catatan |
|---------|------|---------|
| Scraping | Python (`requests`, `BeautifulSoup`/`Playwright`) | Keluaran: JSON per portal per hari |
| Database | MySQL (MySQL Workbench untuk desain ERD dan query) | Simpan skrip `schema.sql`, `load.sql` di repo |
| Pembersihan & EDA | Python (`pandas`, `matplotlib`/`seaborn`/`plotly`) | Kerjakan di notebook yang rapi dan berurutan |
| Statistik diagnostik | `scipy`/`statsmodels` | Chi-square untuk industri vs level/mode kerja; sertakan ukuran efek, bukan p-value saja |
| ML (opsional) | `scikit-learn` | Hanya M1-M3 |
| Dashboard | **Streamlit** + Plotly (rekomendasi) | Alternatif: Dash. Pilih Streamlit karena paling cepat dan mudah dideploy gratis |
| Deployment | Streamlit Community Cloud + repo GitHub | Lihat catatan di bawah |

**Catatan deployment penting:** MySQL lokal Anda tidak bisa diakses oleh aplikasi yang dideploy publik. Solusi yang disarankan: ekspor data bersih final dari MySQL ke **file Parquet/CSV atau SQLite** yang dibaca dashboard. MySQL tetap menjadi bagian proses kerja (dan bisa Anda tunjukkan lewat ERD + skrip SQL), sedangkan dashboard publik membaca snapshot data bersih. Jelaskan pola ini di README.

**Aturan metrik:**
- Gunakan **median** (bukan rata-rata) untuk gaji.
- Selalu tampilkan **n** (jumlah lowongan) di setiap grafik/tabel; sembunyikan atau tandai kategori dengan n < 10.
- Persentase harus menyebutkan penyebutnya (persen dari apa).

---

## 6. Deliverable

| # | Deliverable | Format |
|---|-------------|--------|
| 1 | Data mentah hasil scraping | `data/raw/*.json` |
| 2 | Skema database + ERD | `sql/schema.sql`, gambar ERD |
| 3 | Data bersih final | tabel MySQL + `data/clean/*.parquet` |
| 4 | Notebook analisis (EDA + diagnostik) | `notebooks/01_...ipynb` dst. |
| 5 | Log pembersihan & dokumentasi sumber data | `docs/cleaning_log.md`, `docs/data_sourcing.md` |
| 6 | **Dashboard interaktif** | Aplikasi Streamlit yang bisa dijalankan dan diterapkan |
| 7 | README portofolio | Latar belakang, metodologi, temuan utama, cara menjalankan, screenshot |

### Spesifikasi dashboard
- **Halaman 1: Ringkasan.** KPI card (total lowongan unik, jumlah perusahaan, jumlah industri, jumlah portal), bar chart Top industri, tren waktu.
- **Halaman 2: Industri & Perusahaan.** Distribusi industri, konsentrasi per perusahaan, peta/bar per negara.
- **Halaman 3: Skill.** Skill paling sering diminta, perbandingan skill antar industri (heatmap).
- **Halaman 4: Profil lowongan.** Level pengalaman, pola kerja, gaji (jika data cukup).
- **Halaman 5 (opsional): Hasil ML.**
- **Filter interaktif (sidebar):** rentang tanggal, negara/benua, industri, portal, level, pola kerja, jenis peran. Semua grafik bereaksi terhadap filter.
- **Prinsip desain:** satu pesan per grafik, judul berupa insight (misal "Technology menyumbang 34% lowongan Data Analyst", bukan "Distribusi Industri"), palet warna konsisten, tampilan nyaman di layar laptop, tulisan catatan metodologi singkat di tiap halaman.
- **Bahasa dashboard:** Bahasa Indonesia (lihat Pertanyaan Terbuka Q2).

---

## 7. Batasan & Di Luar Cakupan

- Lowongan di luar bidang data.
- Analisis perusahaan di luar konteks lowongan (laporan keuangan, valuasi, dll.).
- Scraping yang melanggar ToS atau menembus login/paywall.
- Data pribadi individu (recruiter/pelamar).
- Prediksi kondisi pasar kerja masa depan; proyek ini adalah **potret** periode pengumpulan data, bukan peramalan.
- Klaim kausal: analisis diagnostik hanya menunjukkan **asosiasi**, dan harus dinyatakan demikian.

### Keterbatasan yang harus dicantumkan di README (kejujuran analitis)
- Sampel hanya mencerminkan lowongan di portal terpilih, bukan seluruh pasar kerja.
- Bias portal: tiap portal punya basis perusahaan berbeda.
- Periode pendek tidak menangkap musiman.
- Pemetaan industri sebagian bersifat manual/semi-otomatis.

---

## 8. Kriteria Sukses (Checklist)

**Data**
- [ ] Minimal 3 portal dan minimal 1.000 lowongan unik terkumpul (target bisa disesuaikan, dicatat jika berubah)
- [ ] Skema MySQL terimplementasi dengan PK/FK benar dan ERD tersedia
- [ ] Deduplikasi lintas portal selesai, dengan hasil validasi manual yang dilaporkan
- [ ] `Unknown` pada industri di bawah 15% (atau alasannya didokumentasikan)

**Analisis**
- [ ] Semua pertanyaan D1-D5 dan G1-G4, G6 terjawab (G5 jika data gaji memadai) dengan angka, visual, dan satu kalimat insight
- [ ] Setiap temuan menyebut n dan batasannya

**Dashboard**
- [ ] Dashboard berjalan dengan satu perintah dari repo bersih
- [ ] Filter interaktif berfungsi dan semua grafik ikut berubah
- [ ] Angka di dashboard sama dengan hasil query SQL (diverifikasi minimal untuk 5 angka kunci)
- [ ] Dashboard dapat diakses publik (deployed) atau punya panduan menjalankan lokal yang jelas

**Portofolio**
- [ ] README memuat latar belakang, metodologi, temuan utama, keterbatasan, dan screenshot
- [ ] Pemilik proyek dapat menjelaskan **setiap keputusan analitis** secara lisan (tujuan belajar)

---

## 9. Tahapan Proyek

Setiap tahap punya **gerbang persetujuan**: AI berhenti, melaporkan, dan menunggu konfirmasi pemilik sebelum lanjut.

| Tahap | Isi | Keluaran utama | Gerbang |
|-------|-----|--------------|---------|
| 0 | Setup repo, struktur folder, cek legalitas sumber data | `docs/data_sourcing.md` | Daftar portal disetujui |
| 1 | Pengumpulan data (scraper + JSON mentah) | `data/raw/` | Profil data mentah ditinjau |
| 2 | Desain & pembuatan database MySQL, muat data | `schema.sql`, ERD | Skema disetujui |
| 3 | Pembersihan, normalisasi industri, deduplikasi | Data bersih, `cleaning_log.md` | Hasil dedup divalidasi |
| 4 | EDA & analisis deskriptif (D1-D5) | Notebook EDA | Temuan ditinjau |
| 5 | Analisis diagnostik (G1-G6) | Notebook diagnostik | Interpretasi disetujui |
| 6 | (Opsional) Modelling/ML | Notebook ML | Layak/tidak ditentukan pemilik |
| 7 | Dashboard interaktif | Aplikasi Streamlit | Review tampilan dan fungsi |
| 8 | Deployment, README, finalisasi | Dashboard publik + README | Selesai |

---

## 10. Aturan Kerja AI

### 10.1 Peran
AI bertindak sebagai **senior data analyst dan mentor**. Pemilik adalah junior yang ingin belajar. Prioritaskan pemahaman pemilik, bukan kecepatan.

### 10.2 Mode belajar (belajar sambil mengerjakan)
- Pada setiap langkah penting, jelaskan **mengapa** langkah itu dilakukan, dalam 2-4 kalimat (bukan kuliah panjang).
- Pada langkah kunci (misal pemilihan metode dedup, pemilihan uji statistik), berikan **pertanyaan singkat** untuk pemilik sebelum AI mengeksekusi: "Menurut Anda, mana yang lebih tepat dan mengapa?" Lalu koreksi dengan lembut.
- Sesekali berikan **latihan kecil** (misal: "coba tulis query SQL untuk G1, lalu saya review") alih-alih langsung menulis semuanya. Pemilik boleh meminta mode "kerjakan langsung" kapan saja.
- Jelaskan istilah teknis baru satu kali, dengan analogi sederhana.
- Tandai kesalahan umum pemula yang relevan (misal: salah menghitung persentase karena penyebut keliru, melupakan duplikat, kebocoran data pada ML).

### 10.3 Format laporan di akhir tiap tahap (wajib, singkat)
```
## Laporan Tahap X
- Yang dikerjakan: (poin singkat)
- Temuan: (angka konkret)
- Kendala / anomali: (apa, dampak, usulan)
- Keputusan yang perlu dari Anda: (daftar, dengan rekomendasi AI)
- Asumsi yang saya ambil: (daftar)
- Konsep yang dipelajari: (1-3 poin)
- Langkah berikutnya: (satu kalimat)
```

### 10.4 AI HARUS bertanya dulu sebelum:
- Membuang baris/kolom data dalam jumlah signifikan
- Menentukan atau mengubah taksonomi industri
- Memilih ambang dedup final
- Mengisi/imputasi nilai kosong
- Mengonversi mata uang
- Menambahkan library atau alat baru di luar bagian 5
- Mengubah cakupan atau definisi pertanyaan analisis
- Melakukan scraping ke portal yang belum disetujui di Tahap 0

### 10.5 AI TIDAK BOLEH
- Mengubah atau menimpa `data/raw/`
- Mengarang data, angka, atau hasil yang tidak berasal dari perhitungan nyata
- Menyatakan hubungan sebab-akibat dari analisis asosiasi
- Melanjutkan ke tahap berikutnya tanpa persetujuan di gerbang
- Mengirim data sensitif keluar dari mesin lokal
- Mengabaikan ToS/`robots.txt` portal

### 10.6 Verifikasi
- Setiap angka kunci dihitung dengan dua cara bila memungkinkan (SQL dan pandas) dan dibandingkan.
- Setiap kode harus dapat dijalankan ulang dari awal dengan hasil sama (set `random_state`, tanpa path absolut).
- Catat versi library di `requirements.txt`.

### 10.7 Efisiensi token (instruksi untuk AI)
- Jangan mencetak seluruh DataFrame. Gunakan `.head(10)`, `.info()`, `.describe()`, atau agregasi.
- Baca file besar secara parsial (sampel/`head`), jangan membaca utuh ke dalam konteks.
- Simpan hasil antara ke file (`data/interim/`) agar tahap berikutnya tidak mengulang pekerjaan.
- Jangan mengulang isi PRD atau seluruh kode di tiap balasan. Rujuk bagian PRD dengan ID-nya (misal "sesuai 4.2").
- Tulis perubahan kode berupa **diff/bagian yang berubah**, bukan seluruh file, kecuali diminta.
- Tulis ringkasan progres di `PROGRESS.md` di akhir tiap sesi (apa selesai, keputusan, langkah berikut) supaya sesi baru bisa dimulai tanpa riwayat panjang.
- Untuk pekerjaan rutin (formatting, query sederhana), gunakan model yang lebih ringan; model kuat untuk perencanaan, debugging sulit, dan interpretasi.

### 10.8 Struktur folder
```
project-root/
├── PRD.md
├── PROGRESS.md
├── README.md
├── requirements.txt
├── data/
│   ├── raw/        # JSON mentah, READ-ONLY
│   ├── interim/    # hasil antara
│   └── clean/      # data bersih final
├── sql/            # schema.sql, load.sql, query analisis
├── scraper/        # skrip scraping
├── notebooks/      # 01_profiling, 02_cleaning, 03_eda, 04_diagnostic, 05_ml
├── dashboard/      # aplikasi Streamlit
└── docs/           # data_sourcing.md, cleaning_log.md, ERD
```

---

## 11. Risiko & Mitigasi

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| Portal melarang/memblokir scraping | Data tidak terkumpul | Cek ToS di Tahap 0; siapkan dataset publik/API sebagai cadangan |
| Struktur halaman portal berubah | Scraper rusak | Simpan HTML/JSON mentah; scraper modular per portal |
| Duplikasi lintas portal | Jumlah lowongan menggelembung, kesimpulan bias | Prosedur 4.2 + validasi manual |
| Industri tidak konsisten/kosong | D1 tidak akurat | Taksonomi standar + pemetaan + laporan % Unknown |
| Sampel kecil atau bias portal | Kesimpulan lemah | Tampilkan n, cantumkan keterbatasan, jangan overclaim |
| Satu perusahaan mendominasi | Industri tampak dominan secara semu | Analisis G6 |
| Cakupan melebar (terlalu banyak ML) | Proyek tidak selesai | ML bersifat opsional; kerjakan setelah tahap 1-5 selesai |
| Dashboard publik tidak bisa baca MySQL lokal | Deployment gagal | Gunakan snapshot Parquet/SQLite |

---

## 12. Pertanyaan Terbuka (perlu keputusan pemilik)

| ID | Pertanyaan | Rekomendasi AI |
|----|-----------|----------------|
| Q1 | Analisis utama hanya peran "Data Analyst", atau juga membandingkan dengan Data Engineer/Scientist? | Fokus Data Analyst; peran lain sebagai pembanding |
| Q2 | Bahasa dashboard dan README: Indonesia, Inggris, atau keduanya? | Bahasa Indonesia untuk dashboard dan README agar mudah dipahami tim dan pembaca lokal, termasuk catatan belajar |
| Q3 | Fokus geografis: hanya Indonesia, Asia Tenggara, atau global? | Mulai dari Indonesia + beberapa negara pembanding agar sampel tidak terlalu tersebar |
| Q4 | Portal mana saja yang akan dipakai? | Putuskan di Tahap 0 setelah cek ToS |
| Q5 | Berapa lama periode pengumpulan data? | Minimal 4 minggu |
| Q6 | Apakah ML (Tahap 6) ingin dimasukkan? | Putuskan setelah Tahap 5 |
| Q7 | Pengalaman Anda saat ini dengan Python/SQL (agar tingkat bimbingan AI sesuai)? | Isi di bawah |

**Level kemampuan pemilik saat ini:** _(isi: pemula / menengah untuk SQL, Python, statistik, scraping)_

---

## 13. Instruksi Awal untuk AI

Setelah membaca PRD ini:
1. Rangkum pemahaman Anda dalam maksimal 10 baris (tujuan, cakupan, deliverable).
2. Ajukan pertanyaan klarifikasi (maksimal 5) yang masih menghalangi Tahap 0.
3. Usulkan rencana Tahap 0 dan **berhenti menunggu persetujuan**.
4. Jangan mulai scraping atau menulis kode sebelum Tahap 0 disetujui.
