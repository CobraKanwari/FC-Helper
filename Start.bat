@echo off
REM Official double-click start for Kanwari FC Helper
setlocal
cd /d "%~dp0"

echo.
echo  Kanwari FC Helper wird gestartet...
echo.
echo  Das schwarze Fenster verschwindet jetzt,
echo  sobald das Programm laeuft.
echo.

call "%~dp0scripts\resolve_python.bat"
if errorlevel 1 goto no_python

set "PYTHONPATH=%~dp0src;%PYTHONPATH%"

set "KFCH_LAUNCHER=%~dp0tools\runtime\KanwariFCHelper.exe"
set "KFCH_HOST=%~dp0tools\runtime\pythonw_host.exe"
set "KFCH_BOOTSTRAP=%~dp0tools\runtime\bootstrap.pyw"

REM Rebuild launcher if missing or still an old stamped-python-only layout.
if not exist "%KFCH_LAUNCHER%" goto build_launcher
if not exist "%KFCH_HOST%" goto build_launcher
if not exist "%KFCH_BOOTSTRAP%" goto build_launcher
goto launch

:build_launcher
echo  Taskleisten-Launcher wird eingerichtet...
where powershell >nul 2>&1
if errorlevel 1 goto launch_py
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\build_taskbar_launcher.ps1"
if not exist "%KFCH_LAUNCHER%" goto launch_py

:launch
REM Zero-arg launcher — works when pinned to the taskbar (no missing bootstrap args).
start "" "%KFCH_LAUNCHER%"
goto closing

:launch_py
if exist "%~dp0tools\runtime\python_home.txt" (
  for /f "usebackq delims=" %%H in ("%~dp0tools\runtime\python_home.txt") do set "PYTHONHOME=%%H"
)
if exist "%KFCH_BOOTSTRAP%" if exist "%KFCH_HOST%" (
  start "" "%KFCH_HOST%" "%KFCH_BOOTSTRAP%"
  goto closing
)
if defined KFCH_USE_PY (
  where pyw >nul 2>&1
  if not errorlevel 1 (
    start "" pyw -3 -m kanwari_fc_helper
    goto closing
  )
  start "" py -3 -m kanwari_fc_helper
  goto closing
)
for %%I in ("%KFCH_PYTHON_CMD%") do set "PYDIR=%%~dpI"
if exist "%PYDIR%pythonw.exe" (
  start "" "%PYDIR%pythonw.exe" -m kanwari_fc_helper
  goto closing
)
start "" "%KFCH_PYTHON_CMD%" -m kanwari_fc_helper

:closing
ping -n 2 127.0.0.1 >nul
exit /b 0

:no_python
echo FEHLER: Kein funktionierendes Python 3.10+ gefunden.
echo.
echo Bitte Python von https://www.python.org/downloads/ installieren
echo und dabei "Add python.exe to PATH" aktivieren - oder den py-Launcher nutzen.
echo Der Windows-Store-Eintrag "python" reicht nicht.
echo.
pause
exit /b 1
