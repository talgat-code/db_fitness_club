@echo off
chcp 1251 >nul
cd /d "%~dp0sql"
set PGCLIENTENCODING=UTF8
set "PSQL=C:\Program Files\PostgreSQL\18\bin\psql.exe"
if not exist "%PSQL%" set "PSQL=psql"
echo This will create (or REBUILD) the database "fitclub".
echo Close the window to cancel, or enter the password of the postgres user.
"%PSQL%" -q -h 127.0.0.1 -U postgres -d postgres -f run_all.sql
if errorlevel 1 (echo. & echo FAILED: see the message above.) else (echo. & echo DONE.)
pause
