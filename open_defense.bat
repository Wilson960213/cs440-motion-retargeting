@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if /i "%~1"=="pdf" goto pdf
if not exist "docs\CS440_Defense.pptx" goto pdf
start "" "docs\CS440_Defense.pptx"
exit /b
:pdf
if not exist "docs\CS440_Slides.pdf" (
  echo Cannot find the projection PDF. Check docs\README.md.
  pause
  exit /b 1
)
start "" "docs\CS440_Slides.pdf"
