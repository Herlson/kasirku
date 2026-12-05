@echo off
chcp 65001 >nul
title KASIRKU - Pemeriksaan Otomatis
cd /d "%~dp0"

echo.
echo   ==================================================
echo     PEMERIKSAAN APLIKASI KASIRKU
echo   ==================================================
echo.
echo   Skrip ini menguji 120 hal di dalam aplikasi: hitungan uang,
echo   stok, struk, pembatalan transaksi, dan hak akses admin.
echo   Lamanya sekitar 1-2 menit. Tidak ada data Anda yang diubah.
echo.

if exist ".venv\Scripts\python.exe" goto :jalan

echo   Menyiapkan bahan dulu (sekali saja)...
python --version >nul 2>nul
if errorlevel 1 goto :tanpa_python
python -m venv .venv
if errorlevel 1 goto :gagal_venv
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :gagal_install
echo.

:jalan
".venv\Scripts\python.exe" -m pytest
set "HASIL=%errorlevel%"
echo.
echo   --------------------------------------------------
if "%HASIL%"=="0" goto :lulus
echo   HASIL: ADA PEMERIKSAAN YANG GAGAL.
echo   Kirimkan seluruh isi jendela ini (tangkapan layar) kepada
echo   pembuat aplikasi agar diperiksa.
echo   --------------------------------------------------
pause
exit /b 1

:lulus
echo   HASIL: SEMUA LULUS.
echo.
echo   Artinya: 120 pemeriksaan berjalan tanpa satu pun kegagalan.
echo   Aplikasi siap dipakai.
echo   --------------------------------------------------
echo.
echo   Ringkasan resmi terlihat di baris paling bawah, misalnya:
echo       "120 passed"
echo.
pause
exit /b 0

:tanpa_python
echo   Python belum terpasang, jadi pemeriksaan tidak bisa dijalankan.
echo   Unduh di https://www.python.org/downloads/ (centang
echo   "Add python.exe to PATH"), lalu jalankan lagi berkas ini.
pause
exit /b 1

:gagal_venv
echo   Gagal menyiapkan folder kerja. Coba jalankan sebagai administrator.
pause
exit /b 1

:gagal_install
echo   Gagal mengunduh bahan. Periksa sambungan internet lalu ulangi.
pause
exit /b 1