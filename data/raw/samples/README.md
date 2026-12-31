# Sampel

Folder ini menyimpan **sampel kecil** data yang boleh di-commit, sebagai bukti
format dan bukti metodologi.

## Aturan

- Payload penuh (`payload_page###.json`) **tidak** di-commit: ukurannya besar dan
  deskripsi lowongan dapat memuat data pribadi. File mentah tetap tersimpan lokal
  di `data/raw/<source>/<date>/<run_id>/` dan tidak diubah (PRD §4.1).
- Sampel di folder ini sudah melewati normalisasi + redaksi PII, dan hanya memuat
  beberapa record.
- Jangan menambahkan data pribadi ke folder ini.

## Isi

| File | Sumber | Keterangan |
|------|--------|------------|
| `arbeitnow_sample.json` | Arbeitnow | 3 record hasil normalisasi dari run `20261125T041945Z` |

Atribusi: data lowongan dari **Arbeitnow** (https://www.arbeitnow.com).
