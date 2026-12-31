# EDA v3 — Lowongan Peran Data Non-Manual (Snapshot Final)

Dihasilkan oleh `scripts/eda_no_manual_v3.py` dari `data/clean/postings.parquet`.

Folder ini berisi EDA yang diperluas untuk penyerahan portofolio final. Snapshot bersih
final hanya memuat **sumber non-manual**; sampel capture manual 150 baris sebelumnya
sudah dihapus saat pembersihan penyerahan (lihat `docs/cleaning_log.md` dan
`docs/decision_log.md` D-034). Nama folder dipertahankan agar tetap dapat dilacak
dengan sesi sebelumnya.

## Cakupan

| Item | Nilai |
|---|---:|
| Baris manual di dataset bersih final | 0 |
| Lowongan | 24.919 |
| Lowongan unik | 21.255 |
| Lowongan duplikat ditandai | 3.664 |
| Industri diketahui | 20.563 |
| Industri tidak diketahui | 4.356 (17,48%) |
| Pangsa data Stapply | 95,87% |

Baris duplikat tetap ada di dataset dan ditandai dengan `is_duplicate`, tidak dihapus.
Label industri diinferensi (tidak ada portal yang menyediakan industri pemberi kerja);
`Other / Unknown` tetap masuk penyebut kecuali dinyatakan lain di grafik.

## Grafik

| File | Isi |
|---|---|
| `01_data_analyst_industry_distribution.png` | Distribusi industri hanya untuk peran Analis Data (`n = 4.822`). |
| `02_all_vs_unique_industry_ranking.png` | Pangsa industri memakai semua lowongan vs lowongan unik, untuk mengecek apakah deduplikasi mengubah peringkat. |
| `03_volume_vs_employer_breadth.png` | Lowongan vs perusahaan unik per industri, dengan garis acuan lowongan per perusahaan. |
| `04_employer_concentration.png` | Pangsa lowongan suatu industri yang berasal dari 5 pemberi kerja teratas. |
| `05_role_mix_by_industry.png` | Komposisi peran 100% dalam 10 industri teratas. |
| `06_role_lift_heatmap.png` | Representasi berlebih/kurang peran per industri, diukur sebagai lift terhadap pangsa peran keseluruhan. |
| `07_source_sensitivity.png` | Komposisi industri dengan semua data vs tanpa Stapply. |
| `08_country_industry_heatmap.png` | Komposisi industri dalam pasar satu negara teratas. |
| `09_data_completeness_by_source.png` | Cakupan field kunci per sumber, sebagai cek kualitas data. |

Versi interaktif dari tampilan ini adalah dashboard Streamlit (`dashboard/app.py`).

## Temuan utama

1. **Permintaan Analis Data lebih merata antarindustri dibanding komposisi semua peran.**  
   Di antara peran Analis Data (`n = 4.822`), Teknologi masih di posisi pertama dengan 1.319 lowongan (27,35%), tetapi Keuangan & Perbankan dan Konsultan & Layanan Profesional sama-sama 455 (9,44%), disusul Kesehatan & Farmasi 426 (8,83%) dan Logistik & Transportasi 303 (6,28%). Pada komposisi semua peran, Teknologi 42,06%, sehingga tampilan khusus Analis Data memberi gambaran industri yang lebih seimbang.

2. **Deduplikasi tidak mengubah peringkat utama.**  
   Teknologi 42,06% dari semua lowongan dan 41,17% dari lowongan unik. Sebagian besar pangsa industri lain bergerak kurang dari satu poin persentase. Keunggulan Teknologi karena itu bukan artefak baris duplikat.

3. **Teknologi punya volume sekaligus persebaran pemberi kerja.**  
   Teknologi memiliki 10.481 lowongan dari 2.772 perusahaan unik, sekitar 3,78 lowongan per perusahaan. Keuangan & Perbankan punya 2.314 lowongan dari 889 perusahaan (2,60 per perusahaan), sedangkan Konsultan & Layanan Profesional punya 2.133 lowongan dari 626 perusahaan (3,41 per perusahaan). Keunggulan Teknologi tidak hanya digerakkan oleh segelintir pemberi kerja.

4. **Konsentrasi pemberi kerja lebih tinggi di beberapa industri kecil.**  
   Di semua lowongan dengan industri diketahui, 5 pemberi kerja teratas menyumbang 6,36% lowongan. Pangsa 5 teratas sebesar 12,0% di Teknologi, 10,1% di Keuangan & Perbankan, dan 11,6% di Kesehatan & Farmasi. Jauh lebih tinggi di Pemerintahan & Sektor Publik (30,7%) dan Telekomunikasi (67,4%, tetapi hanya `n = 46`). Konsentrasi karena itu merupakan catatan per industri, bukan ciri umum dataset.

5. **Spesialisasi peran berbeda antarindustri.**  
   Lowongan Teknologi terdiri dari 36,4% Insinyur Data, 26,2% Ilmuwan Data, 18,9% Analis Bisnis, dan 12,6% Analis Data. Keuangan & Perbankan 39,3% Analis Bisnis dan 19,7% Analis Data; Konsultan & Layanan Profesional 41,2% Analis Bisnis dan 21,3% Analis Data. Pendidikan 52,5% Analis Data. Heatmap lift memperjelas perbedaan ini: Insinyur Data berlebih 1,30x di Teknologi, Analis Data berlebih 2,77x di Pendidikan, dan Analis Bisnis berlebih 1,65x di Konsultan & Layanan Profesional.

6. **Teknologi tetap pertama tanpa Stapply, tetapi dominasinya lebih kecil.**  
   Stapply menyumbang 95,87% lowongan. Saat Stapply dikeluarkan (`n = 1.029`), Teknologi turun dari 42,06% ke 31,00%, sementara Konsultan & Layanan Profesional naik dari 8,56% ke 14,97% dan Kesehatan & Farmasi dari 6,14% ke 12,05%. Teknologi masih industri terbesar, tetapi besar keunggulannya sebagian mencerminkan komposisi sumber.

7. **Komposisi industri antarnegara tidak seragam.**  
   Di antara lowongan dengan satu negara diketahui dan industri diketahui (`n = 14.677`), Amerika Serikat 43,9% Teknologi, 14,1% Kesehatan & Farmasi, 11,0% Keuangan & Perbankan, dan 9,1% Pemerintahan & Sektor Publik. India 68,9% Teknologi. Singapura 38,2% Teknologi dan 28,6% Konsultan & Layanan Profesional. Jerman 44,5% Teknologi dan 17,7% Konsultan & Layanan Profesional. Ini pola deskriptif dari dataset ini, bukan estimasi pasar kerja nasional.

8. **Mode kerja dan senioritas belum cukup lengkap untuk klaim populasi.**  
   Secara keseluruhan, mode kerja terisi untuk 28,2% lowongan dan senioritas 3,4%. Di Stapply, senioritas terisi 0% dan mode kerja 25,7%. Himalayas jauh lebih lengkap untuk field ini (100% untuk mode kerja dan senioritas), tetapi hanya 831 lowongan. Karena itu mode kerja dan senioritas harus diperlakukan sebagai indikator ketersediaan data, bukan distribusi representatif.

## Aturan interpretasi

- **Lift**: `lift = pangsa peran dalam industri / pangsa peran di semua lowongan dengan industri diketahui`. Lift di atas 1 berarti peran tersebut lebih terwakili di industri itu; di bawah 1 berarti kurang terwakili. Ini deskriptif, bukan kausal.
- **Industri tidak diketahui** dikecualikan dari batang peringkat industri tetapi tetap masuk penyebut kecuali grafik menyatakan lain secara eksplisit.
- **Analisis gaji dikecualikan** karena cakupannya rendah (11,29%) dan mata uangnya berbeda per negara. Gaji hanya ditampilkan di heatmap kelengkapan sebagai cek kualitas data.
- **Stapply adalah snapshot** lowongan yang masih terbuka pada 23-11-2026. Hitungan bulanan dari sumber ini tidak boleh disajikan sebagai tren perekrutan.
- **Tidak ada klaim kausal.** Semua temuan adalah asosiasi deskriptif dalam sampel terkumpul.

## Reproduksi

Dari root proyek:

```bash
python scripts/eda_no_manual_v3.py
```

Skrip menulis sembilan file PNG dan `eda_v3_summary.json` ke folder ini.
