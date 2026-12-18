@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title OralMate - Local setup
set "PYTHONHOME="
set "PYTHONPATH="
set "TCL_LIBRARY="
set "TK_LIBRARY="
set "PIP_CONFIG_FILE=NUL"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\WindowsPowerShell\v1.0"
if /I not "%~1"=="--installer" if not exist "oralmate.py" goto missing
if not exist "setup_local.py" goto missing
if exist ".runtime\python\pythonw.exe" if exist ".runtime\python.ready" goto prepare
echo OralMate - Windows x64
echo First start needs about 3.2 GB of downloads and 5 GB of free space.
echo Python, libraries, llama.cpp and models stay in this folder.
echo Network sources: GitHub, PyPI, Hugging Face, users.iit.uni-miskolc.hu.
echo Press any key to continue, or close this window to cancel.
if /I not "%~1"=="--installer" pause >nul
if not exist ".runtime" mkdir ".runtime"
if exist ".runtime\python.tar.gz" goto verify
echo [1/4] Downloading private Python runtime...
curl.exe -q --proto "=https" --proto-redir "=https" -fsSL --retry 3 --connect-timeout 30 --speed-time 90 --speed-limit 100 -o ".runtime\python.tar.gz.tmp" "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%%2B20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
if errorlevel 1 goto failed
move /y ".runtime\python.tar.gz.tmp" ".runtime\python.tar.gz" >nul
:verify
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $hash=[Security.Cryptography.SHA256]::Create(); $data=[IO.File]::OpenRead('.runtime\python.tar.gz'); try { if ([BitConverter]::ToString($hash.ComputeHash($data)).Replace('-','') -ne '8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932') {exit 1} } finally { $data.Dispose(); $hash.Dispose() }"
if errorlevel 1 goto checksum
tar.exe -xzf ".runtime\python.tar.gz" -C ".runtime"
if errorlevel 1 goto failed
echo verified> ".runtime\python.ready"
:prepare
".runtime\python\python.exe" -I -B -X utf8 setup_local.py
if errorlevel 1 goto failed
if /I "%~1"=="--setup-only" exit /b 0
if /I "%~1"=="--installer" exit /b 0
start "" ".runtime\python\pythonw.exe" -E -s -B -X utf8 oralmate.py
if errorlevel 1 goto failed
exit /b 0
:checksum
if exist ".runtime\python.tar.gz" move /y ".runtime\python.tar.gz" ".runtime\python.tar.gz.bad" >nul
echo Python checksum mismatch. Remove .runtime\python.tar.gz and retry.
goto failed
:missing
echo Please extract the entire ZIP into a writable folder first.
:failed
echo Setup failed. Check your connection, available space and the error above.
echo Run Start.cmd again to retry.
if /I not "%~1"=="--installer" pause
exit /b 1
