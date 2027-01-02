@echo off
setlocal
"%~dp0.venv\Scripts\python.exe" "%~dp0google-home.py" %*
exit /b %ERRORLEVEL%
