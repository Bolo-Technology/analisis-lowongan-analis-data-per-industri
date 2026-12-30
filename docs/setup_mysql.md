# Setup MySQL

Proyek ini memakai **MySQL 8.x** dengan database `da_industry_analysis`.
Ada dua jalur setup; pilih salah satu.

---

## Opsi A — MySQL terpasang sebagai service (disarankan untuk mesin sendiri)

1. Pasang **MySQL Community Server 8.4 LTS** (installer MSI atau `winget install Oracle.MySQL`).
   Catatan: MSI `winget` hanya memasang binary; instance + service tetap harus
   dikonfigurasi (MySQL Configurator atau `mysqld --install` sebagai admin).
2. Pastikan service berjalan:

   ```powershell
   Get-Service *mysql*
   ```

3. Buat database & tabel:

   ```powershell
   .\.venv\Scripts\python.exe load.py --init
   ```

4. Isi `.env`:

   ```dotenv
   MYSQL_HOST=127.0.0.1
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=isi_password_anda
   MYSQL_DATABASE=da_industry_analysis
   ```

---

## Opsi B — MySQL portable tanpa admin (dipakai di mesin pengembangan ini)

Installer MSI memerlukan prompt administrator. Bila itu tidak tersedia, gunakan
arsip ZIP resmi dan jalankan server di port **3307**.

### 1. Unduh & ekstrak

```powershell
New-Item -ItemType Directory -Force .tools | Out-Null
curl.exe -L --fail -o .tools\mysql.zip `
  "https://dev.mysql.com/get/Downloads/MySQL-8.4/mysql-8.4.9-winx64.zip"
Expand-Archive .tools\mysql.zip -DestinationPath .tools\mysql -Force
```

### 2. Inisialisasi data directory (sekali saja)

```powershell
$base = (Resolve-Path ".tools\mysql\mysql-8.4.9-winx64").Path
& "$base\bin\mysqld.exe" --initialize-insecure --basedir="$base" --datadir="$base\..\..\mysql-data" --console
```

> `--initialize-insecure` membuat `root@localhost` **tanpa password**. Ini hanya
> untuk database lokal di laptop; jangan dipakai di server yang dapat diakses publik.

### 3. Jalankan / hentikan server

```powershell
.\scripts\mysql.ps1 start
.\scripts\mysql.ps1 status
.\scripts\mysql.ps1 stop
```

Skrip menjalankan `mysqld` di `127.0.0.1:3307` dengan data di `.tools\mysql-data`
(keduanya di-`.gitignore`).

### 4. Isi `.env`

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3307
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DATABASE=da_industry_analysis
```

### 5. Buat skema & muat data

```powershell
.\.venv\Scripts\python.exe load.py --init
.\.venv\Scripts\python.exe load.py --sync-scrape-log
```

---

## Verifikasi

```powershell
.\.venv\Scripts\python.exe -c @"
import pymysql
c = pymysql.connect(host='127.0.0.1', port=3307, user='root', password='', database='da_industry_analysis')
cur = c.cursor()
cur.execute('SELECT COUNT(*) FROM fact_job_posting')
print('postings:', cur.fetchone()[0])
cur.execute('SELECT source, COUNT(*) FROM fact_job_posting GROUP BY source')
print(cur.fetchall())
"@
```

Hasil yang diharapkan setelah Hari 2: **1.029** baris, terdiri dari
Himalayas 831, Arbeitnow 163, Jobicy 33, RemoteOK 2.

---

## Catatan idempotensi

- `load.py --init` bersifat **destruktif** (DROP + CREATE). Jalankan hanya saat
  ingin membangun ulang database dari nol.
- `load.py` tanpa `--init` melakukan upsert pada kunci
  `(portal_id, external_job_id)`. Menjalankannya dua kali tidak menambah baris.
- `load.py --sync-scrape-log` menyalin `data/raw/_logs/scrape_log.jsonl` ke tabel
  `raw_scrape_log` (10 run pada Hari 2).
