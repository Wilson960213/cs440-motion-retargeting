@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=%CD%\.venv\Scripts\python.exe"
if exist "%PY%" goto check
where py >nul 2>nul
if errorlevel 1 goto plain
py -3.13 -c "import sys" >nul 2>nul
if errorlevel 1 goto plain
py -3.13 -m venv .venv
if errorlevel 1 goto fail
goto check

:plain
python -c "import sys; sys.exit(sys.version_info[:2] != (3,13))"
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto fail

:check
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] != (3,13))"
if errorlevel 1 goto missing
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto fail
"%PY%" -c "import bpy,numpy,imageio_ffmpeg,pymupdf; print('bpy',bpy.app.version_string,'numpy',numpy.__version__)"
if errorlevel 1 goto fail
echo Ready. See scripts\README.md for commands.
exit /b 0

:missing
echo Python 3.13 is required for the Blender environment. Check your Python launcher and .venv.
:fail
echo Setup stopped. No global Python packages were installed.
pause
exit /b 1
