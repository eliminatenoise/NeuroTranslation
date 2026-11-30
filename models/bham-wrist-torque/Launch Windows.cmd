@echo off
setlocal
cd /d "%~dp0"
if defined NEUROTRANSLATE_PYTHON (
    "%NEUROTRANSLATE_PYTHON%" forecast.py %*
) else if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" forecast.py %*
) else (
    py -3 forecast.py %*
)
