# Wireframe low-fidelity KASIRKU

Rancangan antarmuka sembilan layar aplikasi, digambar ulang dari UI yang sudah
jadi. Bentuknya sengaja kasar: hanya garis, kotak, dan teks — tanpa warna,
tanpa ikon bergambar, tanpa bayangan. Tujuannya memperlihatkan **tata letak dan
hierarki informasi**, bukan mempercantik tampilan.

Wireframe ini bukan tangkapan layar. Tangkapan layar aplikasi yang sebenarnya
ada di [`../laporan/images/`](../laporan/images/) dan dipakai di Bab 3–4 laporan.

## Daftar layar

| Kode | Layar | Rute | Peran |
|---|---|---|---|
| WF-01 | Login | `GET /login` | semua |
| WF-02 | Dashboard | `GET /dashboard` | admin, kasir |
| WF-03 | Kasir (POS) | `GET /pos` | admin, kasir |
| WF-04 | Pembayaran | `GET /pos/checkout` | admin, kasir |
| WF-05 | Struk | `GET /sales/{id}/receipt` | admin, kasir |
| WF-06 | Produk | `GET /products` | admin |
| WF-07 | Form produk | `GET /products/new`, `/products/{id}/edit` | admin |
| WF-08 | Transaksi | `GET /sales` | admin, kasir |
| WF-09 | Laporan harian | `GET /reports/daily` | admin |

## Konvensi gambar

| Bentuk | Arti |
|---|---|
| Kotak bergaris penuh | elemen UI yang benar-benar ada di aplikasi |
| Kotak bergaris putus-putus | keterangan penulis, **bukan** bagian antarmuka |
| Kotak gelap penuh | tombol utama (primary action) |
| Kotak putih bergaris | tombol sekunder |
| Label abu-abu di dalam kotak | teks placeholder (contoh isian, bukan data nyata) |
| Teks dicoret | baris berstatus void / nonaktif |
| Badge garis tebal | status yang perlu perhatian (habis, 0) |

Semua data contoh diambil dari `scripts/seed.py` supaya angka di wireframe
sebanding dengan angka di tangkapan layar dan di laporan.

## Berkas

```
docs/wireframe/
  index.html          # halaman daftar semua layar (buka ini lebih dulu)
  wireframe.css       # satu lembar gaya hitam-putih untuk semua layar
  01-login.html ... 09-laporan.html
  wireframe-kasirku.pdf    # sampul + 9 layar, siap dibaca/dicetak (A4 landscape)
  png/                # hasil render 1280 px, untuk disisipkan ke laporan
  png/00-cover.png         # sampul PDF
  png/00-semua-layar.png   # ringkasan 9 layar dalam satu gambar
```

Untuk pemakai yang tidak mau berurusan dengan berkas HTML, arahkan saja ke
`wireframe-kasirku.pdf` — cukup klik dua kali, langsung terbaca.

## Membangun ulang PDF

```bash
~/.venvs/docx-tools/bin/python .hermes/tools/build_wireframe_pdf.py
```

Sampul PDF dibuat dari `.hermes/tools/cover-wireframe.html` (alat lokal, tidak
ikut di repositori). Halaman ringkasan `00-semua-layar.png` sengaja tidak
dimasukkan ke PDF: rasionya 1:2 sehingga tercetak sebagai lembar 60 cm.

## Membangun ulang gambar PNG

Buka `index.html` di peramban untuk melihat semuanya, atau render ulang
gambarnya (butuh Microsoft Edge di Windows atau Chromium di Linux):

```bash
cd docs/wireframe
for f in 01-login 02-dashboard 03-kasir 04-pembayaran 05-struk \
         06-produk 07-form-produk 08-transaksi 09-laporan; do
  "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
    --headless --disable-gpu --hide-scrollbars \
    --window-size=1280,1700 --screenshot="png/$f.png" "$f.html"
done
```

Kanvas 1280 px dipilih agar lebarnya sama dengan tangkapan layar aplikasi,
sehingga perbandingan "rancangan vs hasil" di laporan tidak menyesatkan.