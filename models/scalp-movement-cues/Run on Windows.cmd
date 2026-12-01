@echo off
cd /d "%~dp0"
py -3 classify.py example.npz --out cue-forecast.json
exit /b %ERRORLEVEL%
