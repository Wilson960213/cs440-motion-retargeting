@echo off
setlocal
cd /d "%~dp0..\.." || exit /b 1
set "PY=%CD%\.venv\Scripts\python.exe"
if defined VIRTUAL_ENV set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if not exist "%PY%" (
  echo Activate a project environment or run setup_env.bat from the repository root.
  pause
  exit /b 1
)

echo === CS440 Retargeting Framework ===
echo Using Python: %PY%

echo.
echo [1/5] Smoke test...
"%PY%" tests\smoke_test.py
if errorlevel 1 goto :err

echo.
echo [2/5] Experiments E1-E4...
"%PY%" experiments\run_experiments.py all
if errorlevel 1 goto :err

echo.
echo [3/5] Metric figures...
"%PY%" experiments\make_figures.py
if errorlevel 1 goto :err

echo.
echo [4/5] Visual demo (skeleton comparison + GIF)...
"%PY%" experiments\make_visualization.py
if errorlevel 1 goto :err

echo.
echo [5/5] Blender 3D scene (blend + glb + render)...
"%PY%" scripts\build_blender_demo.py
if errorlevel 1 goto :err

echo.
echo === ALL DONE ===
echo Results in: %CD%\results
echo Open 3D demo: double-click open_demo.bat
pause
exit /b 0

:err
echo.
echo !!! A STEP FAILED - see error above !!!
pause
exit /b 1
