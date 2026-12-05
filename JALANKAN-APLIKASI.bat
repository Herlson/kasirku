@echo off
chcp 65001 >nul
title KASIRKU - Aplikasi Kasir Warung
cd /d "%~dp0"

echo.
echo   ==================================================
echo     KASIRKU - Aplikasi Kasir Warung
echo   ==================================================
echo.

python --version >nul 2>nul
if errorlevel 1 goto :tanpa_python

for /f "tokens=2" %%v in ('python --version 2^>nul') do set "PYVER=%%v"
for /f "tokens=1,2 delims=." %%a in ("%PYVER%") do set "PYMAJ=%%a" & set "PYMIN=%%b"
if not defined PYMAJ set "PYMAJ=0"
if not defined PYMIN set "PYMIN=0"
if %PYMAJ% LSS 3 goto :versi_lama
if %PYMAJ% EQU 3 if %PYMIN% LSS 11 goto :versi_lama

if exist ".venv\Scripts\python.exe" goto :siap

echo   Pemakaian pertama: menyiapkan bahan (1-2 menit, butuh internet).
echo   Mohon jendela ini jangan ditutup dulu.
echo.
python -m venv .venv
if errorlevel 1 goto :gagal_venv
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :gagal_install
echo   Bahan selesai disiapkan.
echo.

:siap
if exist "kasirku.db" goto :jalankan
echo   Menyiapkan contoh data (produk, akun, beberapa transaksi)...
".venv\Scripts\python.exe" -m scripts.seed
if errorlevel 1 goto :gagal_seed
echo.

:jalankan
echo   Aplikasi siap. Browser akan terbuka sendiri sebentar lagi.
echo.
echo     Alamat   : http://127.0.0.1:8000
echo   Akun     : admin / admin123   (pemilik)
echo              kasir / kasir123   (petugas)
echo.
echo   PENTING: jendela hitam ini adalah mesin aplikasinya.
echo   Jangan ditutup selama aplikasi dipakai. Menutup jendela
echo   ini = aplikasi berhenti. Tekan Ctrl+C untuk menghentikan.
echo.

if /i "%~1"=="--tanpa-browser" goto :server
start "" cmd /c "timeout /t 6 >nul & start "" http://127.0.0.1:8000"

:server
".venv\Scripts\python.exe" -m uvicorn app.main:app
goto :akhir

:tanpa_python
echo   Python belum terpasang di komputer ini.
echo.
echo   1. Halaman unduh akan terbuka di browser.
echo   2. Unduh Python versi terbaru, jalankan pemasangnya.
echo   3. PENTING: centang "Add python.exe to PATH" saat memasang.
echo   4. Setelah selesai, jalankan lagi berkas ini.
echo.
start "" https://www.python.org/downloads/
pause
exit /b 1

:versi_lama
echo   Versi Python di komputer ini terlalu lama (%PYVER%).
echo   Aplikasi butuh Python 3.11 atau lebih baru.
echo.
echo   Silakan unduh versi terbaru di https://www.python.org/downloads/
echo   lalu jalankan lagi berkas ini.
echo.
pause
exit /b 1

:gagal_venv
echo   Gagal menyiapkan folder kerja (.venv).
echo   Coba jalankan berkas ini sebagai administrator, atau
echo   pasang ulang Python dengan opsi "Add python.exe to PATH".
pause
exit /b 1

:gagal_install
echo   Gagal mengunduh bahan aplikasi.
echo   Penyebab paling umum: tidak ada sambungan internet.
echo   Sambungkan internet, lalu jalankan lagi berkas ini.
pause
exit /b 1

:gagal_seed
echo   Gagal membuat contoh data.
echo   Hapus berkas kasirku.db (kalau ada) lalu jalankan lagi.
pause
exit /b 1

:akhir
echo.
echo   Aplikasi sudah berhenti. Jendela ini boleh ditutup.
pause