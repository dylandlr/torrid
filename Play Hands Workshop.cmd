@echo off
setlocal
set "UE=C:\Program Files\Epic Games\UE_5.9"
if defined UE_ROOT set "UE=%UE_ROOT%"
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" (
    echo Unreal Editor 5.9 is required for this local hand study.
    pause
    exit /b 1
)
echo TORRID - Greater Vey / editor hand study
echo W A S D walk, Shift run, hold Q listen, H inspect the seed. F8 hides the arms.
echo 7 8 9 show the three power gestures, 0 shows the resting pose. Motions only.
echo The first load may take several minutes while Unreal builds its shaders.
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Torrid.uproject" -game -HandsStudy -WideCity -windowed -ResX=1600 -ResY=900 -NoP4 -NoSplash -NoLiveCoding -NoScreenMessages -NoSteam "-UserDir=%~dp0Saved\HandVisitor" "-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)" "-LocalDataCachePath=%~dp0Saved\HandPreviewCache" "-AbsLog=%~dp0Saved\Logs\HandVisit.log"
endlocal
