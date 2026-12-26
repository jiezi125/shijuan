@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
title Shijuan - localhost
if exist "vendor\rapidocr_onnxruntime" (
  python -c "import sys; sys.path.insert(0,'vendor'); import aiohttp,pymupdf,PIL,reportlab,docx,numpy,onnxruntime,rapidocr_onnxruntime,yaml" >nul 2>nul
  if not errorlevel 1 goto installed
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating local Python environment...
  python -m venv .venv
  if errorlevel 1 goto setup_error
)
".venv\Scripts\python.exe" -c "import aiohttp,pymupdf,PIL,reportlab,docx,numpy,onnxruntime,rapidocr_onnxruntime,yaml" >nul 2>nul
if errorlevel 1 (
  echo Installing the first-run dependencies. This may take a few minutes.
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 goto setup_error
)
".venv\Scripts\python.exe" server.py --open
goto finished
:installed
python server.py --open
:finished
if not errorlevel 1 exit /b 0
pause
exit /b 1
:setup_error
echo Setup failed. Please check Python 3.12+ and internet access, then try again.
pause
exit /b 1
