@echo off
setlocal
cd /d "%~dp0"
if not exist "Torrid.exe" (
    echo Extract the entire archive before starting Ash Stairs.
    pause
    exit /b 1
)
start "" "%~dp0Torrid.exe" -AshStairs -HandsStudy -Rigger -Weave -Iris -Livery -Loom -Kohl -Sable -Enamel -Silk -Umber -Wick -Glaze -Patina -Sienna -Ochre -RiggerEdition=Brine -WideCity -windowed -ResX=3840 -ResY=2160 -ForceRes "-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100" -NoSteam -NoScreenMessages
