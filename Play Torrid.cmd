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
rem The models are not in git, so the new look needs all of them here. One missing would give half an outfit.
set "LOOK="
set "MISSING="
if defined TORRID_PLAIN_PLAYER goto play
for %%F in (
    "Content\Workshop\Player\OakumLeather"
    "Plugins\OakumClockHelmet\Content\SK_Helmet.uasset"
    "Plugins\ThenarHands\Content\Hand\SK_Thenar.uasset"
    "Plugins\ThenarHands\Content\Bracer\SK_CuffsBracer.uasset"
) do if not exist %%F (
    echo Missing: %%~F
    set "MISSING=1"
)
if defined MISSING (
    echo Starting with the plain player instead of Oakum's new look.
    timeout /t 8
    goto play
)
set "LOOK=-HandsStudy -Rigger -Weave -RiggerEdition=OakumLeather -ClockHelmet -NoTestKeys"
rem -DisablePython: the editor's Python plugin makes every memory clean-up about 10 ms longer. The game does not use it.
:play
start "" "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Torrid.uproject" -game %LOOK% -windowed -ResX=1600 -ResY=900 -NoSplash -NoLiveCoding -DisablePython
