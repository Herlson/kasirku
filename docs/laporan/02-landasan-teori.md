# BAB 2 LANDASAN TEORI

Bab ini menjelaskan konsep yang dipakai sebagai dasar perancangan, lalu
memetakan setiap konsep ke bagian kode yang menerapkannya. Teknologi yang
disebut di sini adalah teknologi yang benar-benar dipakai pada proyek, bukan
daftar umum.

## 2.1 Point of Sale (POS)

Point of Sale adalah titik tempat transaksi penjualan dicatat: barang
diidentifikasi, harga dijumlahkan, pembayaran diterima, dan bukti transaksi
diberikan. Sistem POS mengubah proses itu menjadi catatan digital yang dapat
diolah.

Komponen minimum sebuah POS ritel kecil adalah:

1. **Katalog** — daftar barang beserta harga dan stok.
2. **Keranjang** — kumpulan barang yang sedang dibeli pada satu transaksi.
3. **Pembayaran** — nominal diterima dan kembalian.
4. **Bukti transaksi (struk)** — rekaman permanen isi transaksi.
5. **Persediaan** — pengurangan stok akibat penjualan dan pengembalian akibat
   pembatalan.
6. **Laporan** — agregasi transaksi per periode.

KASIRKU menerapkan keenam komponen tersebut. Yang membedakannya dari aplikasi
latihan biasa adalah komponen 4 dan 5 dihubungkan oleh aturan yang dapat diuji:
harga disalin ke baris transaksi, dan stok hanya berubah melalui jalur yang
meninggalkan jejak.

## 2.2 Arsitektur Client-Server dan Berlapis

Aplikasi web bekerja pada pola **client-server**: peramban mengirim permintaan
HTTP, server memproses, lalu mengirim balik HTML. Pada KASIRKU, peramban
berperan sebagai klien tipis: tidak ada logika harga yang dijalankan di
JavaScript, sehingga hasil hitungan tidak dapat dimanipulasi dari sisi pengguna.

Di sisi server, kode dibagi menjadi tiga lapisan dengan tanggung jawab tegas:

| Lapisan | Berkas | Tanggung jawab | Yang tidak boleh ada |
|---|---|---|---|
| **Router** (presentasi HTTP) | `app/routers/*.py` | membaca formulir, memanggil service, memilih template, mengalihkan halaman | aritmetika uang, penulisan stok langsung |
| **Service** (aturan bisnis) | `app/services/*.py` | validasi stok, perhitungan total, nomor invoice, void, agregasi laporan | objek `Request`, HTML |
| **Model** (data) | `app/models.py` | skema tabel, relasi, constraint, properti turunan | pesan galat berbahasa manusia untuk pengguna |

Pemisahan ini memberi dua keuntungan yang dapat dibuktikan. Pertama, aturan
uang menjadi **murni** (`services/pricing.py` tidak mengenal basis data maupun
HTTP), sehingga dapat diuji tanpa menyiapkan apa pun. Kedua, aturan hanya
**punya satu tempat**: kasir tidak dapat melewati pemeriksaan stok karena
pemeriksaan itu berada di fungsi `checkout()`, bukan di halaman.

## 2.3 MVC dan Pemetaannya

Model-View-Controller memisahkan data (model), tampilan (view), dan pengendali
(controller). Kerangka kerja modern seperti FastAPI tidak memaksa pola MVC
klasik; yang lazim adalah pemisahan **router–service–model** seperti di atas.
Padanannya pada proyek ini:

| MVC | Padanan di KASIRKU |
|---|---|
| Model | `app/models.py` (SQLAlchemy) |
| View | `app/templates/*.html` (Jinja2) |
| Controller | `app/routers/*.py` |
| Lapisan domain tambahan | `app/services/*.py` |

Lapisan service adalah tambahan yang disengaja: pada MVC klasik, aturan bisnis
sering menumpuk di controller dan menjadi sulit diuji. Dengan memindahkannya ke
service, controller kembali menjadi penerjemah HTTP yang tipis.

## 2.4 User Story sebagai Teknik Kebutuhan

User story adalah pernyataan kebutuhan dari sudut pandang pengguna dengan pola
*"Sebagai \[aktor\], saya ingin \[tujuan\], agar \[manfaat\]"*. Kekuatannya
terletak pada **kriteria penerimaan**: syarat yang harus terpenuhi agar story
dianggap selesai, dan yang dapat langsung diterjemahkan menjadi pengujian.

Proyek ini memiliki tujuh user story (US-01 sampai US-07) pada
`docs/user-stories.md`, masing-masing dengan kriteria penerimaan dan rute yang
mengimplementasikannya. Pemetaan story → rute → berkas uji dibuat eksplisit
agar tidak ada kebutuhan yang diklaim tanpa bukti.

## 2.5 UML

Unified Modeling Language adalah notasi standar untuk memodelkan perangkat
lunak. Diagram yang dipakai pada proyek ini:

| Diagram | Kegunaan pada proyek | Berkas |
|---|---|---|
| **Use case** | siapa boleh melakukan apa | `docs/uml/use-case.md` |
| **Activity** | alur keputusan proses checkout | `docs/uml/activity-checkout.md` |
| **Sequence** | urutan pesan antarobjek saat checkout | `docs/uml/sequence-checkout.md` |
| **Class** | struktur kelas dan relasi antar lapisan | `docs/uml/class-diagram.md` |
| **ERD** | struktur tabel dan kardinalitas relasi | `docs/uml/erd.md` |

Diagram digambar dengan Mermaid agar tersimpan sebagai teks: dapat dibaca di
GitHub tanpa perkakas tambahan, dapat di-*diff* bersama kode, dan tidak menjadi
berkas biner yang basi. Dua diagram (use case dan activity) memakai
`flowchart` karena Mermaid tidak menyediakan tipe use case maupun bentuk aksi
UML 2.x; semantiknya tetap benar, dan batasan ini dinyatakan terbuka.

## 2.6 Teknologi yang Digunakan

Versi di bawah adalah versi terkunci pada `requirements.txt` saat proyek
diserahkan.

### 2.6.1 Python 3.13 dan FastAPI 0.165.0

Python dipilih karena ekosistemnya matang untuk aplikasi web maupun pengujian.
FastAPI dipilih karena routing berbasis anotasi tipe, validasi formulir bawaan,
dan dokumentasi OpenAPI otomatis. Yang paling relevan bagi proyek ini: FastAPI
memiliki sistem **dependency injection** (`Depends`), yang dipakai untuk
menegakkan hak akses pada satu tempat (`app/deps.py`) dan berlaku untuk semua
rute yang memintanya.

### 2.6.2 SQLAlchemy 2.1.9 dan SQLite

SQLAlchemy adalah ORM yang memetakan kelas Python ke tabel. Gaya yang dipakai
adalah gaya 2.x: `DeclarativeBase` dengan anotasi `Mapped[...]`, sehingga tipe
kolom terbaca dari kode. SQLite dipilih karena berupa satu berkas tanpa server:
warung tidak perlu memasang apa pun, dan pencadangan cukup menyalin satu berkas.

SQLite mematikan penegakan kunci asing secara bawaan; proyek ini
mengaktifkannya lewat `PRAGMA foreign_keys=ON` pada setiap koneksi
(`app/db.py`). Constraint `CHECK` juga dipakai agar aturan seperti
`stock >= 0` tetap berlaku meskipun ada kode yang lupa memeriksanya.

### 2.6.3 Jinja2 3.1.6 dan Bootstrap 5

Jinja2 merender HTML di server. Pendekatan *server-side rendering* dipilih agar
tidak ada langkah build dan tidak ada keadaan yang hanya hidup di peramban.
Bootstrap 5 dimuat dari CDN untuk tata letak dan komponen, sehingga berkas CSS
proyek hanya perlu mengatur hal yang khas: struk dan aturan cetak.

### 2.6.4 bcrypt 5.0.0

Kata sandi tidak pernah disimpan sebagai teks biasa. bcrypt adalah fungsi hash
lambat dengan *salt* per pengguna, dirancang agar penyerangan kamus menjadi
mahal. Proyek ini memakai pustaka `bcrypt` secara langsung, bukan pembungkus
`passlib`, karena `passlib` 1.7.4 memunculkan peringatan deteksi versi terhadap
bcrypt ≥ 4.1 tanpa memberi manfaat tambahan. Panjang kata sandi dibatasi 72 byte
dan permintaan yang lebih panjang **ditolak**, bukan dipotong, agar dua kata
sandi berbeda tidak pernah menghasilkan hash yang sama.

### 2.6.5 itsdangerous 2.2.0

Sesi disimpan pada cookie yang ditandatangani: isinya dapat dibaca pengguna,
tetapi tidak dapat diubah tanpa tanda tangan yang sah. Isi sesi hanya
`user_id` dan `role`; tidak ada kata sandi di dalamnya. Keranjang memakai
penanda tangan terpisah dengan *salt* berbeda, sehingga token keranjang tidak
dapat dipakai sebagai token sesi.

### 2.6.6 pytest 9.2.0

pytest dipilih karena fixture dan parametrisasinya memudahkan pengujian aturan
uang secara menyeluruh. Pengujian memakai basis data sementara di direktori
temp (`tests/conftest.py`), sehingga menjalankan pengujian tidak menyentuh
`kasirku.db` milik pengguna.

## 2.7 Bilangan Bulat untuk Uang

Rupiah tidak memiliki pecahan yang beredar; harga dan pembayaran selalu bilangan
bulat. Karena itu seluruh kolom uang bertipe `Integer`, dan tidak ada `float`
maupun `Decimal` di jalur perhitungan. Konsekuensinya:

- Penjumlahan dan perkalian bersifat eksak — tidak ada galat representasi
  seperti `0.1 + 0.2 != 0.3` pada bilangan pecahan biner.
- Diskon persen dibulatkan **setengah ke atas** ke Rupiah terdekat dengan
  aritmetika bilangan bulat: `(subtotal × persen + 50) // 100`, sehingga
  `1005 × 10% = 100,5` menjadi `101`.
- Aturan pembulatan hanya ada di satu fungsi (`calculate_discount`), dan
  perilakunya diuji langsung.

Pajak, bila diaktifkan, dinyatakan dalam **basis poin** (1% = 100 bp) agar
seluruh perhitungan tetap bilangan bulat. Nilai bawaannya 0 karena warung tidak
memungut PPN.

## 2.8 Ringkasan Bab

Konsep POS memberi daftar komponen yang harus ada; arsitektur berlapis
menentukan tempat setiap komponen; user story memberi cara menurunkan
kebutuhan yang dapat diuji; UML memberi cara mendokumentasikan rancangan; dan
pemilihan teknologi mengikuti batasan nyata (satu komputer, tanpa server basis
data, tanpa langkah build). Bab 3 memakai seluruh landasan ini untuk menyusun
rancangan.