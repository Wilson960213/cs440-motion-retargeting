@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if exist "%~dp0..\venv\Scripts\python.exe" set "PY=%~dp0..\venv\Scripts\python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
"%PY%" scripts\serve_web.py
if errorlevel 1 pause
