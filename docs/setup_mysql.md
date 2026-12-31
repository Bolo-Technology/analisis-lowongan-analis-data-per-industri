# Penyiapan MySQL

Proyek ini memakai **MySQL 8.x** dengan database `da_industry_analysis`.
Ada dua jalur penyiapan; pilih salah satu.

---

## Opsi A — MySQL terpasang sebagai layanan (dipakai di mesin ini)

Mesin ini sudah menjalankan layanan `MySQL2610` di port **3306**
(MYSQL Community Server 8.4 LTS).

### 1. Pastikan layanan berjalan

```powershell
Get-Service MySQL2610
```

### 2. Tambahkan client ke PATH (sekali per sesi PowerShell)

```powershell
$env:PATH += ";C:\Program Files\MySQL\MySQL Server 8.4\bin"
mysql -u root -p
```

### 3. Buat database dan user aplikasi

Jalankan di prompt `mysql>` (ganti `GANTI_PASSWORD_INI`):

```sql
CREATE DATABASE IF NOT EXISTS da_industry_analysis
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'da_app'@'localhost'
  IDENTIFIED BY 'GANTI_PASSWORD_INI';

GRANT ALL PRIVILEGES ON da_industry_analysis.*
  TO 'da_app'@'localhost';

FLUSH PRIVILEGES;
```

### 4. Isi `.env`

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=da_app
MYSQL_PASSWORD=GANTI_PASSWORD_INI
MYSQL_DATABASE=da_industry_analysis
```

### 5. Muat skema dan data

```powershell
.\.venv\Scripts\python.exe load.py --init
.\.venv\Scripts\python.exe load.py
.\.venv\Scripts\python.exe load.py --sync-scrape-log
.\.venv\Scripts\python.exe load.py --apply-clean
```

Urutan ini idempoten: menjalankan ulang tidak menduplikasi baris.
`--apply-clean` mengisi industri, lokasi, dan penanda dedup dari
`data/clean/` (hasil Hari 3).

### 6. Verifikasi

```powershell
& ".\.venv\Scripts\python.exe" -c @"
import pymysql
c = pymysql.connect(host='127.0.0.1', port=3306, user='da_app',
                    password='GANTI_PASSWORD_INI', database='da_industry_analysis')
cur = c.cursor()
cur.execute('SELECT COUNT(*) FROM fact_job_posting')
print('postings:', cur.fetchone()[0])
cur.execute('SELECT COUNT(*) FROM fact_job_posting WHERE is_duplicate = FALSE')
print('unique:', cur.fetchone()[0])
"@
```

Hasil yang diharapkan: `postings: 1029`, `unique: 959`.

---

## Opsi B — MySQL portable tanpa admin (port 3307)

Installer MSI memerlukan prompt administrator. Bila itu tidak tersedia, gunakan
arsip ZIP resmi dan jalankan server di port **3307**.

```powershell
.\scripts\mysql.ps1 start
.\scripts\mysql.ps1 status
```

Lalu isi `.env` dengan `MYSQL_PORT=3307` dan jalankan langkah 5 di atas.
Data portable lama tersimpan di `.tools/mysql-data` (gitignored).

---

## Tabel lain yang berguna

| Kebutuhan | Perintah |
|-----------|----------|
| Reset total (DESTRUKTIF) | `.\.venv\Scripts\python.exe load.py --init` |
| Muat ulang hasil hari 3 saja | `.\.venv\Scripts\python.exe load.py --apply-clean` |
| Cek koneksi tanpa menulis | `.\.venv\Scripts\python.exe load.py --dry-run` |