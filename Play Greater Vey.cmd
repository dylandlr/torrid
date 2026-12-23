@echo off
setlocal
cd /d "%~dp0"
if not defined UE_ROOT set "UE_ROOT=C:\Program Files\Epic Games\UE_5.9"
if exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" if exist "Binaries\Win64\UnrealEditor-Torrid.dll" goto editor
if not exist "Builds\Windows\Torrid.exe" exit /b 1
start "" "Builds\Windows\Torrid.exe" -WideCity -windowed -ResX=1600 -ResY=900
exit /b
:editor
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Torrid.uproject" -game -WideCity -windowed -ResX=1600 -ResY=900 -NoSplash -NoLiveCoding
