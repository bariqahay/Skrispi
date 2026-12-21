# Panduan Demo — LMS Crypto Research (Python Full Manual)

> Dokumen ini buat dipegang saat presentasi. Cetak 1 eksemplar. Target durasi: **8 menit** demo + tanya jawab.

---

## 0. Sebelum demo (5 menit, kerjakan sendiri)

| [ ] | Yang dicek | Kalau gagal |
|---|---|---|
| [ ] | `D:\Skripsi-Python\lms-crypto-research-python-clean\Start.cmd` sudah dijalankan | app-nya belum terbuka |
| [ ] | Console menampilkan `PyPy (crypto) : D:\Skripsi-Python\runtimes\pypy-stage65c-env\...` | isi `LMS_CRYPTO_PYPY` di `.env` |
| [ ] | Console menampilkan `OULAD (data) : C:\Users\...\lms-crypto-research\data` | isi `LMS_OULAD_DIR` di `.env` |
| [ ] | **Latihan 1x** alur Sender→Receiver→Tamper | ulangi sampai lancar |
| [ ] | Volume suara aman, proyektor 1024×700 minimum | app butuh minimum 1024×700 |

**Kalau mau diagnosa cepat:** `Start.cmd --self-test` → harus keluar `self-test OK | arsip D09 terverifikasi`.

---

## 1. Rute demo

| # | Halaman | Menit | Inti yang ditunjuk |
|---|---|---|---|
| 1 | Dashboard | 0,5 | angka ringkasan + arsitektur |
| 2 | Dataset Explorer | 1,5 | preview CSV + verifikasi SHA-256 |
| 3 | Cryptography | 3,0 | encrypt → decrypt → **tolak manipulasi** |
| 4 | Security Results | 1,5 | 4 tab + filter payload |
| 5 | Performance Results | 1,5 | hover batang U05/U06 + filter tabel |
| 6 | Research Documentation | 1,0 | tab **Batasan** |

Navigasi: klik menu di **sidebar kiri**. Breadcrumb di kanan atas selalu nunjuk halaman aktif.

---

## 2. Naskah per halaman

### Halaman 1 — Dashboard (0,5 menit)

**Klik:** *(buka app)*

**Tunjuk:**
- 3 kartu: **Tabel OULAD 3** · **Sesi keamanan 1.440** · **Skenario performa 14**
- Kartu kanan bawah: **Correctness 999.150/999.150 cocok** · **Tamper rejection 11.400/11.400 ditolak**
- Kartu kiri bawah: RSA-KEM 2048 · KDF2-SHA256 · AES-256-CTR manual · HMAC-SHA256 Encrypt-then-MAC

**Katakan:**
> "Aplikasi ini tidak menghitung ulang hasil eksperimen. Dia membaca arsip D07–D09 yang checksum-nya sudah diverifikasi SHA-256, jadi angka yang tampil benar-benar angka yang dipakai di BAB IV."

---

### Halaman 2 — Dataset Explorer (1,5 menit)

**Klik:** sidebar → **Dataset Explorer**

**Langkah:**
1. [ ] Pilih `studentInfo.csv` → set **Record** = 25 → **Muat ulang**
2. [ ] Tab **Metadata & Integritas** → klik **Periksa SHA-256** → tunggu selesai

**Tunjuk:**
- `studentInfo.csv` = 32.593 record / 12 kolom · `studentAssessment.csv` = 173.912 record · `studentVle.csv` = 10.655.280 record
- Catatan di bawah tabel: *"…bukan validasi seluruh CSV"*
- Kolom **SHA-256 acuan** vs **checksum aktual** → cocok

**Katakan:**
> "Dataset dibaca bertahap di background dan tidak pernah ditulis. SHA-256 dihitung dari file CSV asli lalu dibandingkan dengan acuan metadata D07."

---

### Halaman 3 — Cryptography (3 menit) ⭐

**Klik:** sidebar → **Cryptography** → **Buka Sender →**

**Langkah:**
1. [ ] Isi plaintext: `Data LMS Prodi Teknik Informatika_batch_2026`
2. [ ] Pastikan checkbox **Gunakan HMAC-SHA256** tercentang (default nyala)
3. [ ] Klik **Encrypt** → tunggu status *"Enkripsi selesai · backend PyPy Full Manual / algebraic AES S-Box"*
4. [ ] Tunjuk 4 field: **Ciphertext** · **IV** · **Encapsulated key** (256 byte = RSA-2048) · **HMAC tag** (32 byte)
5. [ ] Klik **Teruskan ke Receiver →** → klik **Decrypt**
6. [ ] Tunjuk: *"Autentikasi: HMAC valid"* → plaintext **sama persis**
7. [ ] **PENTING — demo manipulasi:** di Receiver, ubah **1 karakter** di field **Ciphertext** → klik **Decrypt** lagi

**Hasil yang harus muncul di langkah 7:**
- `Autentikasi: DITOLAK`
- `Autentikasi atau parameter gagal`
- Field **Plaintext hasil** = **kosong**

**Katakan (langkah 3–4):**
> "Sender berjalan di proses PyPy terpisah. GUI CPython cuma komunikasi JSON-lines, jadi material kunci tidak pernah melewati batas proses."

**Katakan (langkah 7):**
> "Tag HMAC diverifikasi sebelum AES decrypt dijalankan. Receiver menolak paket, dan pesan errornya sengaja generik supaya tidak membocorkan informasi."

**Kalau ditanya kenapa field-nya bisa diedit:**
> "Sengaja dibiarkan supaya manipulasi bisa diuji. Di mode produksi field ini tidak bisa diedit user."

---

### Halaman 4 — Security Results (1,5 menit)

**Klik:** sidebar → **Security Results**

**Tunjuk:**
- Header: *"Correctness 999.150/999.150 · Tamper ditolak 11.400/11.400"*
- Tab **Correctness & Tamper** → grafik U01 + U02 + tabel Metrik/Lingkup/Percobaan/Berhasil/%
- Tab **Avalanche** (U03) → garis referensi 50%
- Tab **Entropy** (U04) → garis referensi 8 bit/byte
- Tab **Kontrol & IV** → counter ranges & overlap IV

**Interaksi:** dropdown **Filter tabel statistik: payload** → pilih **1 MB** → tabel berubah.

**Katakan:**
> "Empiris pada skenario yang diuji. Garis 50% dan 8 bit/byte itu garis referensi, bukan ambang aman."

---

### Halaman 5 — Performance Results (1,5 menit)

**Klik:** sidebar → **Performance Results**

**Langkah:**
1. [ ] Tab **Waktu U05** → **hover mouse ke batang** → tooltip: `1 MB · Enkripsi · HMAC aktif — mean … ms; sample SD … ms; n=30`
2. [ ] Tab **Throughput U06** → hover (satuan MB/s, sumbu linear)
3. [ ] Tab **HMAC U07** → tabel Selisih ms berpasangan + kolom *Pasangan negatif*
4. [ ] Tab **Tabel & sumber daya** → ganti **Pass** PRIMARY→COMPONENT, **Mode** WITH_HMAC→WITHOUT_HMAC, **Metrik** → `cpu_percent`

**Katakan (hover):**
> "Angka exact-nya bisa dibaca langsung dari grafik — mean, sample SD, dan n=30 per titik."

**Katakan (cpu_percent NA):**
> "CPU NA itu resolution-limited, bukan nol. Working-set endpoint juga bukan peak RAM."

---

### Halaman 6 — Research Documentation (1 menit)

**Klik:** sidebar → **Research Documentation**

**Tunjuk 6 tab:** Overview · Arsitektur · Algoritma · Metode · **Batasan** · Referensi

**Fokuskan ke tab Batasan.** Bacakan kalimat ini:
> "Avalanche dan entropy bukan bukti keamanan formal. Temuan High penggantian seluruh sesi RSA-KEM masih terbuka, bersama replay, C=0, side-channel, dan IV lintas restart. ISO/IEC 18033-2:2006 Clause 11.5 belum diverifikasi langsung dari teks lengkap; tidak ada klaim sertifikasi maupun produksi."

**Katakan:**
> "Ini batas yang saya akui sendiri di BAB IV, bukan disclaimer template."

---

## 3. Angka yang perlu hafal

| Angka | Arti |
|---|---|
| 3 tabel OULAD | studentInfo 32.593 · studentAssessment 173.912 · studentVle 10.655.280 record |
| **1.440** skenario keamanan | protokol `D07-PY-A-v1`, 30 pengulangan terukur |
| **999.150** | pemeriksaan correctness byte-per-byte, 100% cocok |
| **11.400** | skenario tamper, 100% ditolak sebelum AES decrypt |
| **14** skenario performa PRIMARY | total 1.962 baris di `performance-statistics.csv` |
| 30 | pengulangan terukur per titik (mean ± sample SD) |
| 256 byte | encapsulated key RSA-2048 |
| 32 byte | HMAC-SHA256 tag |
| 16 KiB | batas plaintext demo |
| 9 grafik | U01–U07, U09–U10 (U08 dilewati, nilainya di Tabel F) |
| Backend | *PyPy Full Manual / algebraic AES S-Box* |

---

## 4. Pertanyaan yang mungkin datang

**"Kenapa implementasi kriptografi manual? Bukannya ada library?"**
> "Betul, membuat kriptografi sendiri secara umum tidak disarankan untuk produksi. Ini prototipe penelitian: saya perlu mengukur karakteristik implementasi manual pada data OULAD, dan PyPI tidak menyediakan RSA-KEM lengkap beserta derivasi berlabel KDF2 yang dipakai protokol saya. Yang tetap pakai utilitas standar hanya RNG sistem, perbandingan tag, GUI, dan visualisasi — primitifnya manual."

**"Apa bedanya dengan kalau pakai library?"**
> "Perbedaannya ada di objek yang diukur: karakteristik waktu, memori, dan throughput implementasi manual pada satu backend PyPy, dengan protokol dan encoding yang saya definisikan eksplisit supaya bisa dibandingkan dengan versi Java."

**"Kenapa GUI pakai CPython tapi kripto jalan di PyPy?"**
> "Hasil eksperimen diambil dari backend PyPy Full Manual, jadi worker kriptografinya harus PyPy agar hasilnya konsisten. GUI dipisah supaya GUI tidak ikut terukur di dalam proses eksperimen, dan keduanya berkomunikasi lewat JSON lines."

**"Checksum SHA-256 itu untuk apa?"**
> "Untuk membuktikan data yang ditampilkan aplikasi sama persis dengan data yang dipakai saat eksperimen, dan bahwa source code tidak berubah sejak baseline D07. Worker juga memverifikasi hash source tiap kali start."

**"Avalanche 50% itu standar aman?"**
> "Bukan, itu heuristik. Mean avalanche ~50% menunjukkan difusi yang baik, tapi bukan pembuktian keamanan. Saya tulis begitu di bagian batasan."

**"Di mana private key-nya?"**
> "Dibuat per sesi di memori worker, tidak pernah ditampilkan. Vault DPAPI hanya dipakai harness eksperimen dan tidak disertakan."

**"Ini bisa dipakai produksi?"**
> "Tidak. Ini prototipe penelitian. Saya tidak mengklaim sertifikasi atau readiness produksi, dan temuan High penggantian sesi RSA-KEM masih terbuka."

**"Kenapa U08 tidak ada?"**
> "U08 itu overhead HMAC dalam persen; U07 sudah overhead dalam milidetik, jadi U08 redundant. Nilainya tetap lengkap di `hmac-overhead-statistics.csv` dan Tabel F."

---

## 5. Larangan klaim

- ❌ "Aplikasi ini aman" / "sudah terverifikasi ISO"
- ❌ "999.150 transaksi berhasil" → itu **pemeriksaan byte-per-byte pada skenario uji**
- ❌ "Avalanche 50% berarti aman"
- ❌ "Data asli terenkripsi" → jangan masukkan data sensitif ke demo
- ✅ "Prototipe penelitian, algoritma manual, hasil empiris pada skenario yang diuji, dengan batasan yang dinyatakan eksplisit."

---

## 6. Plan B

| Gejala di layar | Tindakan |
|---|---|
| "Operasi gagal atau worker PyPy tidak tersedia" | `LMS_CRYPTO_PYPY` belum ke-detect → isi di `.env`, restart |
| Dataset Explorer error | `LMS_OULAD_DIR` kosong → isi di `.env`, restart |
| Halaman Security/Performance kosong | jalankan `Start.cmd --self-test` → diagnostik arsip D09 |
| `pip install` gagal (PyPI diblokir) | **jangan** install — `Start.cmd` sudah pakai runtime lokal |
| PyPy lambat saat Encrypt pertama | normal, ±2 detik sekali. Setelah itu sesi aktif,LANJUT. |
| Tiba-tiba app freeze | tutup paksa, jalankan ulang; tidak ada data yang hilang (app read-only) |
