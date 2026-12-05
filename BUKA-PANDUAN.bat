@echo off
chcp 65001 >nul
title KASIRKU - Membuka Panduan
cd /d "%~dp0"

if exist "docs\PANDUAN-PENGGUNA.docx" (
  start "" "docs\PANDUAN-PENGGUNA.docx"
  exit /b 0
)

echo   Berkas panduan (docs\PANDUAN-PENGGUNA.docx) tidak ditemukan.
echo   Buka saja berkas docs\PANDUAN-PENGGUNA.md dengan Notepad.
pause