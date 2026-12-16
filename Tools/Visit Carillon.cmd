@echo off
setlocal
cd /d "%~dp0"
if not exist "Torrid.exe" (
    echo Extract the entire archive before starting Ash Stairs.
    pause
    exit /b 1
)
start "" "%~dp0Torrid.exe" -AshStairs -HandsStudy -Rigger -Weave -Iris -Livery -Loom -Kohl -Sable -Enamel -Silk -Umber -Wick -Glaze -Patina -Sienna -Ochre -RiggerEdition=Brine -WideCity -AtCarillon -UserDir="%~dp0CarillonVisit" -windowed -ResX=1920 -ResY=1080 -NoSteam -NoScreenMessages
