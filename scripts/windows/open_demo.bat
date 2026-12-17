@echo off
setlocal
cd /d "%~dp0..\.." || exit /b 1
set "BL=%CD%\blender_gui\blender-5.1.2-windows-x64\blender.exe"
set "BLEND=%CD%\results\blender\retarget_demo.blend"
if not exist "%BL%" (
  echo Blender not found at %BL%
  echo Run: setup_env.bat  then  .venv\Scripts\python.exe scripts\install_blender_gui.py
  pause
  exit /b 1
)
if not exist "%BLEND%" (
  echo Demo scene not found. Build it first:
  echo   .venv\Scripts\python.exe scripts\build_blender_demo.py
  pause
  exit /b 1
)
start "" "%BL%" "%BLEND%"
