@echo off
setlocal
cd /d "%~dp0"
if not exist "Torrid.exe" (
    echo Extract the entire archive before starting Ash Stairs.
    pause
    exit /b 1
)
start "" "%~dp0Torrid.exe" -AshStairs -HandsStudy -Rigger -Weave -Iris -Livery -RiggerEdition=Brine -WideCity -windowed -ResX=1600 -ResY=900 -NoSteam -NoScreenMessages
