@echo off
REM Sets KFCH_PYTHON_CMD to a working interpreter: py -3 or a real python.exe.
REM Never selects the Windows Store stub under WindowsApps.
set "KFCH_PYTHON_CMD="
set "KFCH_USE_PY="

where py >nul 2>&1
if errorlevel 1 goto :try_python

py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 goto :try_python

set "KFCH_USE_PY=1"
set "KFCH_PYTHON_CMD=py -3"
exit /b 0

:try_python
for /f "delims=" %%I in ('where python 2^>nul') do (
  echo %%I | findstr /i "\\WindowsApps\\" >nul
  if errorlevel 1 (
    "%%I" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if not errorlevel 1 (
      set "KFCH_PYTHON_CMD=%%I"
      exit /b 0
    )
  )
)

exit /b 1
