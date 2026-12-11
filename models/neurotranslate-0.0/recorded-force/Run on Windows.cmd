@echo off
setlocal
if defined PYTHON (
  "%PYTHON%" -B "%~dp0forecast.py" %*
) else (
  py -3 -B "%~dp0forecast.py" %*
)
set "RESULT=%errorlevel%"
if "%~1"=="" pause
exit /b %RESULT%
