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

echo === CS440 Retargeting Framework - real-asset path (needs bpy) ===
echo Using Python: %PY%

echo.
echo [1/5] Real experiments E1-E4 on Xbot.glb...
"%PY%" experiments\run_real_experiments.py all
if errorlevel 1 goto :err

echo.
echo [2/5] Real figures + results\csv\real_summary.md...
"%PY%" experiments\make_real_figures.py
if errorlevel 1 goto :err

echo.
echo [3/5] Real-model demo (render + composite)...
"%PY%" scripts\build_real_demo.py
if errorlevel 1 goto :err
"%PY%" scripts\compose_real_demo.py
if errorlevel 1 goto :err

echo.
echo [4/5] Refresh the archived E1-E4 slides (docs\archive\E1-E4_baseline.pptx)...
"%PY%" docs\build_slides.py
if errorlevel 1 goto :err

echo.
echo [5/5] Verify recorded results against the current defense without rewriting it...
"%PY%" tests\defense_deck.py
if errorlevel 1 goto :err

echo.
echo === Baseline complete. The defense and report were left unchanged. ===
pause
exit /b 0

:err
echo.
echo !!! A STEP FAILED - see error above !!!
pause
exit /b 1
