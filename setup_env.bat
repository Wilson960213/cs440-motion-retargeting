@echo off
cd /d "%~dp0"

rem Keep ALL downloads / cache on D drive, never C drive.
set "PIP_CACHE_DIR=%~dp0.pip-cache"
set "TEMP=%~dp0.temp"
set "TMP=%~dp0.temp"
if not exist "%PIP_CACHE_DIR%" mkdir "%PIP_CACHE_DIR%"
if not exist "%TEMP%" mkdir "%TEMP%"

set "BASEPY=%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\python.exe"

echo === Creating venv on D drive ===
"%BASEPY%" -m venv .venv
if errorlevel 1 goto :err

echo === Installing dependencies (cache on D drive) ===
.venv\Scripts\python.exe -m pip install --cache-dir "%PIP_CACHE_DIR%" -r requirements.txt
if errorlevel 1 goto :err

echo.
echo === Done. Verify: ===
.venv\Scripts\python.exe -c "import bpy,numpy; print('bpy',bpy.app.version_string,'numpy',numpy.__version__)"
pause
exit /b 0

:err
echo !!! install failed !!!
pause
exit /b 1
