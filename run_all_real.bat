@echo off
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\python.exe"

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
echo [4/5] Rebuild slides from the CSVs (docs\cs440_final_slides.pptx)...
"%PY%" docs\build_slides.py
if errorlevel 1 goto :err

echo.
echo [5/5] Rebuild report PDF (docs\cs440_final_report.pdf, needs headless Chrome)...
"%PY%" docs\build_report.py
if errorlevel 1 goto :err

echo.
echo === ALL DONE (real-asset path) ===
pause
exit /b 0

:err
echo.
echo !!! A STEP FAILED - see error above !!!
pause
exit /b 1
