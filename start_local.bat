@echo off
setlocal
cd /d "%~dp0"
python -X utf8 start_local.py
if errorlevel 1 pause
