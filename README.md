# LMS Crypto Research — Python (Full Manual)

Prototipe desktop untuk karakteristik keamanan empiris dan performa enkripsi
data-at-rest LMS. Implementasi kriptografi (RSA-KEM, KDF2-SHA256, AES-256-CTR,
HMAC-SHA256) ditulis manual; GUI memakai PySide6.

## Isi repo

```
src/lms_crypto/       primitif kriptografi manual
src/lms_crypto_ui/    GUI, controller, IPC, dan worker JSON-lines
results/development-07-python/full-20261214-01/   run-config + final-manifest D07
results/development-08-python/full-20261214-01/   final-manifest D08
results/development-09-python/                    agregat final D09 + 9 grafik
Start.cmd             launcher Windows
```

`results/development-09-python/manifest-sha256.json` dipakai aplikasi untuk
memverifikasi checksum setiap artefak sebelum ditampilkan. Isi `results/` di repo
ini sudah diverifikasi dan **harus tetap sama** — mengubahnya membuat halaman
Security/Performance/Documentation gagal memuat data.

## Kebutuhan

- Python >= 3.12 (CPython untuk GUI)
- PySide6-Essentials 6.10.1 (dideklarasikan sebagai extra `gui`)
- PyPy 3.12 (opsional, hanya untuk demo Cryptography)

## Instalasi

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[gui]"
```

Instalasi **harus editable** (`-e`). Aplikasi mencari folder `results/` relatif
terhadap root repo, jadi `results/` dan `src/` harus tetap berada di folder yang
sama seperti saat repo ini dibuat.

Alternatif tanpa instalasi, jalankan dari root repo:

```bash
PYTHONPATH=src python -m lms_crypto_ui
```

## Menjalankan

### Cara tercepat (Windows)

Double-click `Start.cmd`. Script mencari interpreter sendiri (`.venv` lokal, lalu
runtime GUI yang sudah ada, lalu `python` di PATH), menyetel `PYTHONPATH`,
`LMS_CRYPTO_PYPY`, dan `LMS_OULAD_DIR` otomatis, lalu membuka aplikasi.

Uji tanpa membuka window:

```
Start.cmd --self-test
```

Mode ini memverifikasi checksum arsip D09, membangun seluruh halaman, dan
menampilkan ringkasan dashboard. Keluar dengan kode 0 bila semua benar.

Variabel `LMS_CRYPTO_PYPY` dan `LMS_OULAD_DIR` bisa diisi lewat file `.env`
di root repo (lihat `.env.example`).

### Manual

```bash
python -m lms_crypto_ui
```

Variabel lingkungan (lihat `.env.example`):

| Variabel | Fungsi |
| --- | --- |
| `LMS_OULAD_DIR` | Folder dataset OULAD (3 CSV: `studentInfo`, `studentAssessment`, `studentVle`). Kosongkan bila dataset explorer tidak dipakai. |
| `LMS_CRYPTO_PYPY` | Path ke `python.exe` PyPy. Kosongkan bila halaman Cryptography tidak dipakai — worker menolak jalan di interpreter non-PyPy. |

Tanpa `LMS_OULAD_DIR`, Dataset Explorer akan mencari `data/` di root repo, lalu
fallback ke `dataset_dir` yang tercatat di run-config D07.

## Menu aplikasi

Dashboard, Dataset Explorer, Cryptography, Security Results, Performance
Results, Research Documentation.

Di halaman Cryptography pilih **Sender** untuk mengenkripsi, lalu **Receiver**
untuk mendekripsi pada sesi yang sama. Mode HMAC memverifikasi tag sebelum
dekripsi; mode tanpa HMAC adalah baseline demonstrasi tanpa integritas setara.
Jangan memasukkan data sensitif asli ke demo.

## Batasan

Prototipe penelitian, bukan sistem produksi dan bukan sertifikasi keamanan
kriptografi. Dataset OULAD asli, raw output eksperimen D07/D08, private key
DPAPI, dan checkpoint tidak disertakan di repo ini.
