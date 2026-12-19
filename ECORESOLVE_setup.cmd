@echo off
rem One-time setup (separate from launching): rebuilds app\data from the frozen Phase-6 evidence.
rem Needs the research environment (.venv) and the local caches; reads research data, never writes it.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The research environment .venv was not found. See README: python -m venv .venv, then
  echo .venv\Scripts\python.exe -m pip install -e .[survival,stac,dev]
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "scripts\phase7_build_app_data.py"
if errorlevel 1 (echo Data build failed; see the message above. & pause & exit /b 1)
echo App data rebuilt. Start the app with ECORESOLVE.cmd
endlocal
