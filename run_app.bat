@echo off
REM Kanwari FC Helper - start desktop app (Windows)
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"

call "%~dp0scripts\resolve_python.bat"
if errorlevel 1 goto no_python

if defined KFCH_USE_PY goto run_py
"%KFCH_PYTHON_CMD%" -m kanwari_fc_helper %*
goto after_run

:run_py
py -3 -m kanwari_fc_helper %*

:after_run
set "ERR=%ERRORLEVEL%"
if not "%ERR%"=="0" goto run_failed
exit /b 0

:run_failed
echo.
echo FEHLER: Die App konnte nicht gestartet werden (Exit-Code %ERR%).
pause
exit /b %ERR%

:no_python
echo.
echo FEHLER: Kein funktionierendes Python 3.10+ gefunden.
echo.
echo Bitte Python von https://www.python.org/downloads/ installieren
echo und dabei "Add python.exe to PATH" aktivieren - oder den py-Launcher nutzen.
echo Der Windows-Store-Eintrag "python" reicht nicht.
echo.
pause
exit /b 1
