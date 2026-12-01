@echo off
setlocal
if defined NEUROTRANSLATE_PYTHON (
  "%NEUROTRANSLATE_PYTHON%" "%~dp0predict.py" %*
) else (
  py -3 "%~dp0predict.py" %*
)
exit /b %errorlevel%
