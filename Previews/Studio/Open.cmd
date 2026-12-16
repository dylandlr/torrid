@echo off
cd /d "%~dp0..\.."
python -B Tools\studio.py init
start "" /b pythonw -B Tools\studio.py watch
start "" "%~dp0index.html"
