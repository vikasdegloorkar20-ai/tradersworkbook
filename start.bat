@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe server.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py -3 server.py
  ) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
      python server.py
    ) else (
      echo Python is not installed. Install Python 3.10+ and run: pip install -r requirements.txt
    )
  )
)
pause
