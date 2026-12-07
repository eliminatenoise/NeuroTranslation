@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto python
py -3 run_example.py
exit /b %errorlevel%
:python
python run_example.py
exit /b %errorlevel%
