@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 start.py
goto finish
:usepython
where python >nul 2>nul
if errorlevel 1 goto missing
python start.py
goto finish
:missing
echo Install 64-bit Python 3.12 from python.org, then run this file again.
pause
exit /b 1
:finish
if errorlevel 1 pause
