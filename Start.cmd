@echo off
cd /d "%~dp0"
if not exist snapshot.js python app.py --snapshot
python app.py
pause
