@echo off
rem ECORESOLVE - survey planning in Karnataka (historical research prototype).
rem Double-click, or run from a terminal in this folder:  ECORESOLVE.cmd  [--port 8765] [--no-browser]
rem Runs a local server on 127.0.0.1 only and opens your browser. No internet, no admin rights.
setlocal
cd /d "%~dp0"
set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY (py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=py -3")
if not defined PY (python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul && set "PY=python")
if not defined PY (
  echo ECORESOLVE needs Python 3.9 or newer, which was not found.
  echo Install it from python.org ^(choose "Install for me only"; no admin rights needed^) and run this file again.
  pause
  exit /b 1
)
if not exist "app\data\manifest.json" (
  echo The application data is missing. Run ECORESOLVE_setup.cmd once ^(needs the research environment^),
  echo or use the ready-made distribution in dist\.
  pause
  exit /b 1
)
%PY% "app\server.py" %*
if errorlevel 1 (
  echo.
  echo ECORESOLVE stopped with a problem ^(see the message above^). Nothing was changed.
  pause
)
endlocal
