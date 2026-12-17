@echo off
cd /d "%~dp0"
echo Trader's Workbook team engine
echo.
if not defined ANTHROPIC_API_KEY (
  echo Set ANTHROPIC_API_KEY in .env, or paste it below ^(used in this window only^).
  set /p ANTHROPIC_API_KEY=API key ^(leave blank if using .env^): 
  cls
)
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe engine.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py -3 engine.py
  ) else (
    python engine.py
  )
)
pause
