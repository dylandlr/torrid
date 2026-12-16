@echo off
setlocal
set "UE=C:\Program Files\Epic Games\UE_5.9"
if defined UE_ROOT set "UE=%UE_ROOT%"
if not exist "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" (
    echo Unreal Editor 5.9 is required for this local hand study.
    pause
    exit /b 1
)
echo TORRID - Greater Vey / Ash Stairs
echo W A S D walk, Shift run, hold Q listen, H inspect the seed. F8 hides the arms.
echo 7 8 9 show the three power gestures, 0 shows the resting pose. Motions only.
echo 1 Ash Stairs, 2 Old Chimes, 3 Glass Hill, 4 Cold Foundry, 5 Salt Apron.
echo Press Q once near each landmark to collect all five readings on this visit.
echo E near a door enters. E by the lift changes floor. C returns to the street.
echo The first load may take several minutes while Unreal builds its shaders.
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Torrid.uproject" -game -AshStairs -HandsStudy -WideCity -windowed -ResX=1600 -ResY=900 -NoP4 -NoSplash -NoLiveCoding -NoScreenMessages -NoSteam "-UserDir=%~dp0Saved\AshVisitor" "-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)" "-LocalDataCachePath=%~dp0Saved\HandPreviewCache" "-AbsLog=%~dp0Saved\Logs\AshVisit.log"
endlocal
