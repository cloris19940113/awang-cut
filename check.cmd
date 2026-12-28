@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  set "PYTHON=python"
) else (
  set "PYTHON=py -3"
)
%PYTHON% -B scripts\doctor.py
if errorlevel 1 exit /b 1
%PYTHON% -B tests\portable.py
exit /b %errorlevel%
