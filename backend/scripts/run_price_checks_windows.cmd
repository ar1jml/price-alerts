@echo off
cd /d "%~dp0\.."
"%~dp0\..\..\.venv\Scripts\python.exe" -m app.tasks.run_price_checks
