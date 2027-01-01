@echo off
setlocal
cd /d "%~dp0"
where php.exe >nul 2>nul || (echo Install PHP CLI and add it to PATH.& exit /b 1)
php -r "exit(PHP_VERSION_ID >= 80300 && extension_loaded('session') ? 0 : 1);" || (echo PHP CLI 8.3+ with sessions required.& exit /b 1)
if exist ".venv\Scripts\python.exe" goto verify
py -3 -c "import sys; sys.exit(sys.version_info[:2] < (3, 12))" >nul 2>nul
if not errorlevel 1 goto launcher
python.exe -c "import sys; sys.exit(sys.version_info[:2] < (3, 12))" >nul 2>nul || (echo Install Python 3.12+ and add it to PATH.& exit /b 1)
python.exe -m venv --without-pip .venv || exit /b 1
goto verify
:launcher
py -3 -m venv --without-pip .venv || exit /b 1
:verify
".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info[:2] < (3, 12))" || (echo Python 3.12+ required.& exit /b 1)
echo Ready. Run START.bat.
