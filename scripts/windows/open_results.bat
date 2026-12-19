@echo off
rem Double-click entry point for the historical E1-E4 baseline: opens the results page
rem first (videos, contact sheets, E1-E4 tables and figures), then the folder
rem so the raw CSVs and PNGs are one click away.
setlocal
cd /d "%~dp0..\.." || exit /b 1

set "PAGE=%CD%\results\blender_real\index.html"
set "FIGS=%CD%\results\figures"
set "CSV=%CD%\results\csv"

if not exist "%PAGE%" (
  echo Results page not found at %PAGE%
  echo Build it first:
  echo   .venv\Scripts\python.exe scripts\build_real_demo.py
  echo   .venv\Scripts\python.exe scripts\compose_real_demo.py
  pause
  exit /b 1
)

start "" "%PAGE%"
start "" explorer "%CSV%"
