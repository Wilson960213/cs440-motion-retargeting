@echo off
rem Open the baked anime motion showcase in the bundled Blender GUI.
rem 11 Mixamo clips on 3 VRoid avatars, baked to ordinary keyframes on one
rem 881-frame timeline: viewport goes to camera view / material preview and
rem starts looping playback automatically (scripts\anime_view.py).
setlocal
cd /d "%~dp0..\.." || exit /b 1
set "BL=%CD%\blender_gui\blender-5.1.2-windows-x64\blender.exe"
set "BLEND=%CD%\results\blender_anime\anime_showcase.blend"
set "VIEW=%CD%\scripts\anime_view.py"

if not exist "%BL%" (
  echo Blender GUI not found at %BL%
  echo Install it with:  .venv\Scripts\python.exe scripts\install_blender_gui.py
  pause
  exit /b 1
)
if not exist "%BLEND%" (
  echo Scene not found: %BLEND%
  echo Build it first:  .venv\Scripts\python.exe scripts\build_anime_blend.py
  pause
  exit /b 1
)
start "" "%BL%" "%BLEND%" --python "%VIEW%"
