@echo off
setlocal
cd /d "%~dp0"

rem --- env dari .env (hanya variabel LMS_*, komentar diabaikan) ---
if exist "%~dp0.env" for /f "usebackq tokens=1,* delims==" %%A in (`findstr /b /c:"LMS_" "%~dp0.env"`) do set "%%A=%%B"

set "PYTHONPATH=%~dp0src"
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"

rem --- pilih interpreter GUI ---
set "PY="
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY if exist "%~dp0venv\Scripts\python.exe" set "PY=%~dp0venv\Scripts\python.exe"
if not defined PY if exist "D:\Skripsi-Python\runtimes\gui-cpython312-env\Scripts\python.exe" set "PY=D:\Skripsi-Python\runtimes\gui-cpython312-env\Scripts\python.exe"
if not defined PY for %%I in (python.exe) do if not "%%~$PATH:I"=="" set "PY=%%~$PATH:I"
if not defined PY goto no_python

"%PY%" -c "import PySide6" >nul 2>&1
if errorlevel 1 goto no_pyside

rem --- runtime PyPy untuk halaman Cryptography (opsional) ---
if not defined LMS_CRYPTO_PYPY if exist "D:\Skripsi-Python\runtimes\pypy-stage65c-env\Scripts\python.exe" set "LMS_CRYPTO_PYPY=D:\Skripsi-Python\runtimes\pypy-stage65c-env\Scripts\python.exe"

rem --- dataset OULAD (opsional, hanya untuk Dataset Explorer) ---
if not defined LMS_OULAD_DIR if exist "%~dp0data" set "LMS_OULAD_DIR=%~dp0data"

if /I "%~1"=="--self-test" goto self_test

echo.
echo  LMS Crypto Research - Python Full Manual
echo  --------------------------------------------
echo  Interpreter   : %PY%
echo  PyPy (crypto) : %LMS_CRYPTO_PYPY%
echo  OULAD (data)  : %LMS_OULAD_DIR%
echo.
"%PY%" -m lms_crypto_ui
exit /b %errorlevel%

:self_test
set "QT_QPA_PLATFORM=offscreen"
"%PY%" -c "from PySide6.QtWidgets import QApplication;from lms_crypto_ui.views import MainWindow;from lms_crypto_ui.data import ResearchResults;a=QApplication([]);w=MainWindow();assert w.research_archive is not None, 'arsip D09 gagal diverifikasi';print('self-test OK | arsip D09 terverifikasi | dashboard:',ResearchResults().summary())"
set "RC=%errorlevel%"
if not "%RC%"=="0" echo [GAGAL] self-test berakhir dengan kode %RC%.
pause
exit /b %RC%

:no_python
echo [ERROR] Python tidak ditemukan. Pasang Python 3.12 lalu ulangi.
pause
exit /b 1

:no_pyside
echo [ERROR] PySide6 belum terpasang pada interpreter ini.
echo         Jalankan: "%PY%" -m pip install -e ".[gui]"
pause
exit /b 1
