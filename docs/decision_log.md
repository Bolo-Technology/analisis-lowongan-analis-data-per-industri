# Decision Log

> Setiap keputusan ireversibel atau yang memengaruhi angka utama dicatat di sini
> **sebelum** dieksekusi (PRD §10.4). Pemilik proyek menyetujui ringkasan rencana
> pada 2026-11-25.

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
| D-022 | 2026-11-25 | **Gate G2 PASS** — lanjut Hari 3, **Plan B tidak diaktifkan** | 1.029 lowongan unik (target 800; stretch 1.000) | 317 Data Analyst; bias portal wajib dilaporkan (D-002) |

---

## Keputusan yang masih terbuka

| ID | Pertanyaan | Dibutuhkan sebelum | Status |
|----|-----------|--------------------|--------|
| O-001 | Portal Indonesia mana yang ToS-nya disetujui? | Hari 2 pagi | **Selesai** — tidak ada; D-016 |
| O-002 | Apakah `git` dipasang dan repo diinisialisasi? | Hari 2 | **Selesai** — Git 2.56.1 + repo lokal |
| O-003 | G5 (gaji) layak dianalisis? | Hari 5 | Terbuka — cakupan 29,2%, 9 mata uang |
| O-004 | ML dikerjakan? | Hari 7 | Terbuka (D-006) |
| O-005 | Berapa cakupan pemetaan industri yang dapat diterima? | Hari 3 | **Selesai** — `Unknown` 11,0% (D-023/D-027) |
| O-006 | Apakah Business Analyst masuk analisis utama atau tetap pembanding? | Hari 3 | Terbuka — saat ini pembanding |
| O-007 | Sumber kurs & tanggal kurs untuk `salary_usd_est`? | Hari 5 | Terbuka |
| O-008 | Bagaimana menangani 12,3% lowongan >30 hari? | Hari 3 | **Keputusan sementara** — pertahankan + laporkan subset 14 hari (CL-008); final di Hari 4 |

| D-023 | 2026-11-25 | Pemetaan industri **4 lapis**: override manual → aturan nama → skor kata kunci (lead 800 char bobot 2, body bobot 1) → `Other / Unknown`; ambang skor 3,0 dan margin 0,25 | Konservatif: lebih baik `Unknown` daripada salah industri | `Unknown` 11,0% (Gate 3 <15% PASS); precision 84% (lapisan aturan 72%) |
| D-024 | 2026-11-25 | Industri ditetapkan **per perusahaan** (skor dijumlahkan lintas posting), bukan per posting | `dim_company.industry_id` tunggal; mencegah satu perusahaan muncul di dua industri | 728 perusahaan; 355 entri override manual |
| D-025 | 2026-11-25 | Dedup final: kunci eksak **company + title**, fuzzy 90, jendela ±14 hari, plus guard level/req-id | Validasi 50 pasangan memberi precision 96% | 70 baris ditandai duplikat (tidak dihapus); sensitivity 85/90/95 dicatat |
| D-026 | 2026-11-25 | Lokasi diparse dengan **kamus deterministik** (164 negara, 90 kota) + aturan multi-negara | Data lokasi sangat heterogen; kamus dapat diaudit dan diuji | `Unknown` 0,7%; 92 baris multi-negara |
| D-027 | 2026-11-25 | **Gate G3 PASS** — lanjut Hari 4 | `Unknown` 11,0% (<15%) dan precision dedup 0,96 (≥0,90) | O-005 ditutup; O-008 tetap: laporkan semua vs 14 hari terakhir |
