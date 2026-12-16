@echo off
chcp 65001 >nul
cd /d "%~dp0app"
set PYTHONUTF8=1
if exist .venv\Scripts\python.exe goto :packages
echo Creating the Python environment...
python -m venv .venv || goto :error
:packages
.venv\Scripts\python -c "import flask, psycopg" 2>nul && goto :run
echo Installing Flask and psycopg, please wait...
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || goto :error
:run
echo.
echo Open http://127.0.0.1:5000   Press Ctrl+C to stop.
.venv\Scripts\python app.py
if errorlevel 1 goto :error
goto :eof
:error
echo.
echo FAILED: see the message above.
pause
