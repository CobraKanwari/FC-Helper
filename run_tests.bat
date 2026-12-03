@echo off
REM Kanwari FC Helper - run automated tests (Windows)
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"

call "%~dp0scripts\resolve_python.bat"
if errorlevel 1 goto no_python

if defined KFCH_USE_PY goto tests_py
"%KFCH_PYTHON_CMD%" -m pip install -q -r requirements-dev.txt
if errorlevel 1 goto pip_fail
"%KFCH_PYTHON_CMD%" -m pytest -q
goto after_tests

:tests_py
py -3 -m pip install -q -r requirements-dev.txt
if errorlevel 1 goto pip_fail
py -3 -m pytest -q

:after_tests
if errorlevel 1 goto tests_fail
echo.
echo All tests passed.
exit /b 0

:tests_fail
echo.
echo Tests fehlgeschlagen.
pause
exit /b 1

:pip_fail
echo.
echo FEHLER: pip install ist fehlgeschlagen.
pause
exit /b 1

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
