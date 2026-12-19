@echo off
rem Open the real rigged-GLB comparison scene in the bundled Blender GUI.
rem Two scenes exist: Xbot (joint-visible mannequin, 30 frames) and Soldier
rem (textured character, 32 frames). Press 1 or 2 within 8 seconds, else 1.
rem scripts\view_camera.py switches the viewports to the scene camera on launch,
rem otherwise the file opens in user perspective framing the whole 11 m floor.
setlocal
cd /d "%~dp0..\.." || exit /b 1

set "BL=%CD%\blender_gui\blender-5.1.2-windows-x64\blender.exe"
set "XBOT=%CD%\results\blender_real\xbot\real_demo.blend"
set "SOLDIER=%CD%\results\blender_real\soldier\real_demo.blend"
set "VIEW=%CD%\scripts\view_camera.py"

if not exist "%BL%" (
  echo Blender not found at %BL%
  echo Run: setup_env.bat  then  .venv\Scripts\python.exe scripts\install_blender_gui.py
  pause
  exit /b 1
)
if not exist "%XBOT%" (
  echo Scene not found: %XBOT%
  echo Build it first:
  echo   set CHAR=Xbot.glb ^&^& .venv\Scripts\python.exe scripts\build_real_demo.py
  pause
  exit /b 1
)

echo.
echo   1  Xbot     real skinned mesh, 67 bones, 30 frames   [default]
echo   2  Soldier  textured character, 49 bones, 32 frames
echo.
choice /c 12 /n /t 8 /d 1 /m "Open which scene: "
if errorlevel 2 goto soldier

start "" "%BL%" "%XBOT%" --python "%VIEW%"
exit /b 0

:soldier
if not exist "%SOLDIER%" (
  echo Scene not found: %SOLDIER%
  echo Build it first:
  echo   set CHAR=Soldier.glb ^&^& .venv\Scripts\python.exe scripts\build_real_demo.py
  pause
  exit /b 1
)
start "" "%BL%" "%SOLDIER%" --python "%VIEW%"
exit /b 0
