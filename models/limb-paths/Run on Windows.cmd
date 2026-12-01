@echo off
cd /d "%~dp0"
py -3 forecast.py example.json --out forecast.json
if errorlevel 1 exit /b 1
echo Forecast saved to forecast.json
