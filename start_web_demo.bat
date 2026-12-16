@echo off
rem Start the local web demo (three.js + @pixiv/three-vrm) and open it in the browser.
rem assets\web is self-contained: index.html + app.js + style.css + vendor\ + data\.
rem models\ is copied from assets\rigs\anime\ here (it is gitignored, not duplicated in git).
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\python.exe"

if not exist "%~dp0assets\web\models\AvatarSample_A.vrm" (
  echo Copying VRM avatars into assets\web\models\ ...
  if not exist "%~dp0assets\web\models" mkdir "%~dp0assets\web\models"
  copy /y "%~dp0assets\rigs\anime\*.vrm" "%~dp0assets\web\models\" >nul
)

echo.
echo   Anime Motion Lab (web)  ->  http://127.0.0.1:8137/
echo   Keep this window open while using the page; close it to stop the server.
echo.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Milliseconds 900; Start-Process 'http://127.0.0.1:8137/'"
"%PY%" -m http.server 8137 --bind 127.0.0.1 --directory "%~dp0assets\web"
