@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
set "SCRIPT=%ROOT%fetlife_inbox_monitor.py"
set "PYTHONW=%ROOT%runtime\python\Scripts\pythonw.exe"
if not exist "%SCRIPT%" (
  echo Cannot find "%SCRIPT%".
  exit /b 2
)
if not exist "%PYTHONW%" (
  echo Cannot find "%PYTHONW%".
  exit /b 2
)
start "" "%PYTHONW%" -B "%SCRIPT%" %*
exit /b %errorlevel%
