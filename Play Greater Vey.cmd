@echo off
setlocal
cd /d "%~dp0"
if not exist "Builds\Windows\Torrid.exe" exit /b 1
start "" "Builds\Windows\Torrid.exe" -WideCity -windowed -ResX=1600 -ResY=900

