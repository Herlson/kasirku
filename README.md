# KASIRKU — Aplikasi Kasir Warung

Aplikasi kasir (Point of Sale) sederhana untuk warung/kafe: kelola produk,
transaksi penjualan dengan stok terkendali, struk yang bisa dicetak ulang,
void transaksi oleh admin, dan laporan harian (omzet, laba kotor, produk
terlaris) dengan ekspor CSV.

> Status: dalam pengembangan. Bagian ini dilengkapi pada tahap akhir proyek
> (lihat `docs/`). Struktur lengkap, tangkapan layar, dan cara menjalankan akan
> ditulis setelah implementasi selesai.

## Stack

- Python 3.13
- FastAPI + Uvicorn
- SQLAlchemy 2.x + SQLite
- Jinja2 + Bootstrap 5 (CDN)
- pytest

## Rencana dokumentasi

- `docs/user-stories.md` — daftar user story dan acceptance criteria
- `docs/uml/` — ERD, class diagram, sequence, activity, use case (Mermaid)
- `docs/laporan/` — laporan Bab 1–5

## Lisensi

MIT — lihat `LICENSE`.