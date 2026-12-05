# KASIRKU — Aplikasi Kasir Warung

Aplikasi kasir (Point of Sale) untuk warung/kafe: kelola produk dan stok,
transaksi penjualan dengan stok terkendali, struk yang bisa dicetak ulang,
void transaksi oleh admin, serta laporan harian (omzet, laba kotor, produk
terlaris) dengan ekspor CSV.

Dibuat sebagai proyek mata kuliah Rekayasa Perangkat Lunak.

**Tidak paham pemrograman?** Baca dulu
[`docs/PANDUAN-PENGGUNA.md`](docs/PANDUAN-PENGGUNA.md) (atau versi Word:
[`docs/PANDUAN-PENGGUNA.docx`](docs/PANDUAN-PENGGUNA.docx)). Panduan itu ditulis
tanpa istilah teknis: cukup klik dua kali berkas `.bat`.

## Daftar isi

- [Fitur](#fitur)
- [Cara tercepat (tanpa terminal)](#cara-tercepat-tanpa-terminal)
- [Persyaratan](#persyaratan)
- [Instalasi](#instalasi)
- [Konfigurasi](#konfigurasi)
- [Data demo](#data-demo)
- [Menjalankan aplikasi](#menjalankan-aplikasi)
- [Akun demo](#akun-demo)
- [Pengujian](#pengujian)
- [Struktur proyek](#struktur-proyek)
- [Batasan yang diketahui](#batasan-yang-diketahui)
- [Lisensi](#lisensi)

## Fitur

- Login dengan dua peran: **admin** (pemilik) dan **kasir** (petugas).
  Hak akses diperiksa di server, bukan hanya disembunyikan di tampilan.
- Kelola produk dan kategori (tambah, ubah, nonaktifkan, cari).
- Stok masuk (restock) yang tercatat sebagai mutasi stok.
- Layar kasir: cari produk, keranjang, ubah jumlah, diskon, pembayaran,
  dan kembalian.
- Struk yang bisa dicetak dan dicetak ulang berdasarkan nomor invoice.
- Void transaksi oleh admin: stok dikembalikan, transaksi tidak dihapus.
- Laporan harian: omzet, laba kotor, item terjual, produk terlaris,
  rincian metode pembayaran, dan ekspor CSV.

## Persyaratan

| Kebutuhan | Versi | Catatan |
|---|---|---|
| Python | 3.11 – 3.14 | diuji di 3.13 dan 3.14 (Linux & Windows) |
| pip | terbaru | ikut terpasang bersama Python |
| Git | 2.x | untuk mengkloning repositori |
| uv | opsional | mempercepat pembuatan venv dan instalasi |

Tidak perlu Node.js, tidak perlu database server — data disimpan di SQLite
(satu berkas, otomatis dibuat).

Cek versi Python Anda:

```bash
python3 --version
```

Python 3.14 sudah diuji dan lulus seluruh 120 pengujian, jadi versi terbaru
dari python.org aman dipakai. Kalau Anda ingin versi tertentu tanpa mengubah
Python sistem, `uv` bisa memasangnya (`uv python install 3.13`).

> Catatan Windows: `requirements.txt` memberi penanda `sys_platform != "win32"`
> pada `uvloop` karena pustaka itu hanya untuk Linux/macOS. Tanpa penanda
> tersebut, `pip install` di Windows gagal saat membangun `uvloop`.

## Cara tercepat (tanpa terminal)

Untuk pemakai Windows yang tidak ingin menyentuh terminal, tersedia tiga berkas
yang cukup diklik dua kali:

| Berkas | Kegunaan |
|---|---|
| `JALANKAN-APLIKASI.bat` | Menyiapkan bahan pada pemakaian pertama, mengisi data demo, membuka browser, lalu menjalankan aplikasi |
| `JALANKAN-TES.bat` | Menjalankan 120 pemeriksaan otomatis dan menerjemahkan hasilnya ke bahasa awam |
| `BUKA-PANDUAN.bat` | Membuka panduan pemakaian (Word) |

Keduanya membuat `.venv` sendiri bila belum ada, jadi tidak perlu menyiapkan
apa pun selain Python. Jendela hitam yang muncul adalah proses servernya —
menutup jendela itu menghentikan aplikasi.

## Instalasi

Semua perintah dijalankan dari **direktori akar proyek** (folder yang berisi
`app/`, `requirements.txt`, dan `README.md`).

### 1. Kloning repositori

```bash
git clone https://github.com/Herlson/kasirku.git kasirku
cd kasirku
```

### 2. Buat virtual environment

Dengan `uv` (disarankan):

```bash
uv venv .venv --python 3.13
```

Tanpa `uv`:

```bash
python3.13 -m venv .venv
```

Aktifkan:

```bash
# Linux / macOS / WSL
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Windows CMD
.venv\Scripts\activate.bat
```

### 3. Pasang dependensi

```bash
pip install -r requirements.txt
```

Jika memakai `uv`:

```bash
uv pip install -r requirements.txt
```

`requirements.txt` berisi versi terkunci (pinned) agar hasilnya sama di
komputer lain. `requirements.in` hanya berisi dependensi langsung.

### 4. Siapkan berkas konfigurasi

```bash
cp .env.example .env
```

Lalu isi `SECRET_KEY` dengan nilai acak. Generate dengan:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Salin hasilnya ke `.env`:

```dotenv
SECRET_KEY=nilai-acak-hasil-generate
STORE_NAME=Warung Berkah Jaya
STORE_ADDRESS=Jl. Merdeka No. 17, Bandung
STORE_PHONE=0812-0000-0000
TAX_BASIS_POINTS=0
```

> `.env` **tidak** ikut ter-commit (sudah masuk `.gitignore`) karena berisi
> kunci rahasia. Jangan pernah men-commit berkas ini.

### 5. Siapkan database dan data demo

```bash
python -m scripts.seed
```

Perintah ini membuat `kasirku.db` beserta 2 pengguna, 3 kategori, 15 produk,
dan 5 transaksi contoh (dua tanggal berbeda, satu sudah di-void) — sehingga
laporan dan fitur void bisa langsung dicoba tanpa input manual.

Untuk mengulang dari nol:

```bash
python -m scripts.seed --force
```

> `--force` menghapus seluruh tabel. Jangan dipakai pada data sungguhan.

## Konfigurasi

Semua pengaturan dibaca dari environment atau berkas `.env`:

| Variabel | Default | Keterangan |
|---|---|---|
| `SECRET_KEY` | (tidak aman) | kunci tanda tangan cookie sesi — wajib diganti |
| `STORE_NAME` | Warung Berkah Jaya | tercetak di struk |
| `STORE_ADDRESS` | Jl. Merdeka No. 17, Bandung | tercetak di struk |
| `STORE_PHONE` | 0812-0000-0000 | tercetak di struk |
| `TAX_BASIS_POINTS` | `0` | pajak dalam basis poin; `1100` = 11%; `0` = tanpa pajak |
| `KASIRKU_DB` | `./kasirku.db` | lokasi berkas SQLite |

Pajak default `0` karena warung umumnya tidak memungut PPN. Jika diaktifkan,
pajak dihitung dari subtotal setelah diskon.

## Data demo

Setelah `python -m scripts.seed`, database berisi:

| Data | Jumlah |
|---|---|
| Pengguna | 2 (admin, kasir) |
| Kategori | 3 |
| Produk | 15 (makanan, minuman, kebutuhan rumah) |
| Transaksi | 5 — dua hari terakhir, 1 sudah void |
| Mutasi stok | 10 |

Tanggal transaksi dibuat relatif terhadap hari ini, jadi laporan "hari ini"
dan "kemarin" langsung ada isinya.

## Menjalankan aplikasi

```bash
python -m uvicorn app.main:app --reload
```

Buka <http://127.0.0.1:8000> — Anda akan diarahkan ke halaman login.

Gunakan `python -m uvicorn` (bukan hanya `uvicorn`) agar perintah tetap
bekerja meskipun folder `Scripts/` atau `bin/` venv belum ada di `PATH`.

Alur singkat untuk mencoba:

1. Login sebagai **kasir**, buka menu **Kasir**.
2. Tambahkan beberapa produk, ubah jumlah, klik **Lanjut ke pembayaran**.
3. Isi uang dibayar (lebih besar dari total), klik **Bayar & cetak struk**.
4. Login sebagai **admin**, buka **Laporan** untuk melihat omzet dan laba.
5. Dari **Transaksi**, klik **Void** pada salah satu transaksi — stok kembali
   dan transaksi hilang dari omzet.

## Akun demo

| Peran | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Kasir | `kasir` | `kasir123` |

> Ganti kata sandi ini sebelum dipakai di lingkungan nyata. Akun demo dibuat
> oleh `scripts/seed.py`.

## Pengujian

```bash
python -m pytest
```

Seluruh 120 pengujian harus lulus. Cakupannya: aritmetika uang (diskon,
pembulatan, pajak), hashing kata sandi dan token sesi, aturan checkout
(stok, pembayaran kurang, nomor invoice, snapshot harga), void dan
pengembalian stok, laporan (void tidak dihitung), serta penjagaan hak akses.

Pengujian memakai database sementara di direktori temp — berkas
`kasirku.db` Anda tidak tersentuh.

## Struktur proyek

```
app/
  main.py          # aplikasi FastAPI, pemasangan router
  config.py        # konfigurasi dari environment/.env
  db.py            # engine, session, PRAGMA foreign_keys
  models.py        # User, Category, Product, Sale, SaleItem, StockMovement
  security.py      # bcrypt + cookie sesi bertanda tangan
  deps.py          # current_user, require_admin
  templating.py    # environment Jinja2 + filter rupiah
  services/        # aturan bisnis: cart, checkout, void, reports, pricing
  routers/         # auth, dashboard, pos, products, sales, reports
  templates/       # halaman Jinja2 (Bootstrap 5 via CDN)
  static/          # CSS, termasuk aturan cetak struk
scripts/seed.py    # data demo
tests/             # 120 pengujian pytest
docs/              # user story, UML, wireframe, laporan
```

## Dokumentasi

| Berkas | Isi |
|---|---|
| [`docs/PANDUAN-PENGGUNA.md`](docs/PANDUAN-PENGGUNA.md) | Panduan pemakaian bahasa awam (.docx tersedia) |
| [`docs/user-stories.md`](docs/user-stories.md) | 7 user story dengan kriteria penerimaan, rute, dan berkas uji |
| [`docs/uml/`](docs/uml/) | ERD, class, use case, activity, dan sequence diagram (Mermaid) |
| [`docs/wireframe/`](docs/wireframe/) | Wireframe low-fidelity 9 layar (HTML + PNG 1280 px + PDF) |
| [`docs/laporan/`](docs/laporan/) | Laporan Bab 1-5 + daftar pustaka (Markdown) |
| [`docs/laporan/kasirku-laporan.docx`](docs/laporan/kasirku-laporan.docx) | Laporan siap cetak (Word) |

Diagram pada berkas Markdown memakai Mermaid, sehingga langsung tampil di
GitHub tanpa perkakas tambahan. Versi gambar dari diagram yang sama tertanam di
dalam laporan `.docx`.

## Batasan yang diketahui

Ditulis terbuka agar jelas ini keputusan sadar, bukan kekurangan yang
terlewat:

- **SQLite + satu kasir.** Cocok untuk satu terminal. Banyak kasir menulis
  bersamaan akan saling mengunci; untuk itu perlu PostgreSQL.
- **Tanpa migrasi skema.** Tabel dibuat dengan `create_all`. Perubahan skema
  setelah ada data akan butuh Alembic.
- **Tanpa proteksi CSRF** pada form. Umum untuk proyek kuliah, tetapi bukan
  standar produksi.
- **Struk dicetak lewat browser** (CSS `@media print`), bukan integrasi
  printer thermal (ESC/POS).
- **Uang disimpan sebagai integer Rupiah.** Rupiah tidak punya pecahan yang
  beredar, jadi tidak ada pembulatan tersembunyi.
- **Keranjang disimpan di cookie** yang ditandatangani, dengan batas ukuran
  sekitar 4 KB — cukup untuk belanja warung.

## Lisensi

MIT — lihat [LICENSE](LICENSE).