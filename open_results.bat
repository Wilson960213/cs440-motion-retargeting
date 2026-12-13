@echo off
rem Double-click entry point for the CS440 deliverable: opens the results page
rem first (videos, contact sheets, E1-E4 tables and figures), then the folder
rem so the raw CSVs and PNGs are one click away.
cd /d "%~dp0"

set "PAGE=%~dp0results\blender_real\index.html"
set "FIGS=%~dp0results\figures"
set "CSV=%~dp0results\csv"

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
