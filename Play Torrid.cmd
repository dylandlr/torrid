@echo off
setlocal
cd /d "%~dp0"
if not defined UE_ROOT set "UE_ROOT=C:\Program Files\Epic Games\UE_5.9"
if exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" if exist "Binaries\Win64\UnrealEditor-Torrid.dll" goto editor
if exist "Builds\Windows\Torrid.exe" (
    start "" "Builds\Windows\Torrid.exe" -windowed -ResX=1600 -ResY=900
    exit /b
)
if not exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" exit /b 1
if not exist "Binaries\Win64\UnrealEditor-Torrid.dll" (
    powershell -NoProfile -File "%~dp0Tools\Build.ps1"
    if errorlevel 1 (
        pause
        exit /b 1
    )
)
if not exist "Binaries\Win64\UnrealEditor-Torrid.dll" exit /b 1
:editor
rem Oakum in his coat, clockwork helmet and fitted hands. Set TORRID_PLAIN_PLAYER=1 to play without them.
set "LOOK="
if not defined TORRID_PLAIN_PLAYER if exist "Content\Workshop\Player\OakumLeather" set "LOOK=-HandsStudy -Rigger -Weave -RiggerEdition=OakumLeather -ClockHelmet -NoTestKeys"
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Torrid.uproject" -game %LOOK% -windowed -ResX=1600 -ResY=900 -NoSplash -NoLiveCoding
