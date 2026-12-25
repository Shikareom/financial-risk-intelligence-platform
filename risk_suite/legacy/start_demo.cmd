@echo off
setlocal
cd /d "%~dp0.."
set "V=%LOCALAPPDATA%\FinancialRiskDemo314"
if not exist "%V%\Scripts\python.exe" (
  py -3.14 -m venv "%V%" || goto problem
)
set "P=%V%\Scripts\python.exe"
"%P%" -c "import fastapi,uvicorn; assert fastapi.__version__=='0.141.1' and uvicorn.__version__=='0.52.1'" >nul 2>&1
if errorlevel 1 (
  "%P%" -m pip install -r risk_demo\requirements.txt || goto problem
)
echo Open http://127.0.0.1:8765 in your browser after the server starts.
echo Use Ctrl+C to stop.
"%P%" -m risk_demo
if errorlevel 1 goto problem
exit /b 0
:problem
echo Setup or launch failed. Read the error above and see START_HERE.md.
pause
exit /b 1
