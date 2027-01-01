@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" goto venv
py -3 -c "import sys; sys.exit(sys.version_info[:2] < (3, 12))" >nul 2>nul
if not errorlevel 1 goto launcher
python.exe engine\serve.py %*
exit /b
:launcher
py -3 engine\serve.py %*
exit /b
:venv
".venv\Scripts\python.exe" engine\serve.py %*
exit /b
