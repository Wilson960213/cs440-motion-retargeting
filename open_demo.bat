@echo off
cd /d "%~dp0"
set "BL=%~dp0blender_gui\blender-5.1.2-windows-x64\blender.exe"
set "BLEND=%~dp0results\blender\retarget_demo.blend"
if not exist "%BL%" (
  echo Blender not found at %BL%
  echo Run: setup_env.bat  then  scripts\install_blender_gui.bat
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
