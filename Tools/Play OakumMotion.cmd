@echo off
setlocal
cd /d "%~dp0.."
title Torrid / Oakum
echo Vesper / Clockwork / Unmasked    F4
echo Expressions    N  X  Z       Turn    ,  .       Nod    -  =
echo Rear    Backslash       Orbit    [  ]       Zoom    Right mouse
echo Portrait    O       View    F6
if not exist "%CD%\Content\Workshop\Player\OakumLeather\Live\SK_Rigger_Base.uasset" (
  echo The Oakum leather motion assets are required.
  pause
  exit /b 1
)
set "UEBIN=C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
if defined UE_ROOT set "UEBIN=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
set "LOOK=-AshStairs -WideCity -HandsStudy -Rigger -Weave -RiggerEdition=OakumLeather -Loom -Silk -OakumMotion -WardenStillLocks -windowed -ResX=1920 -ResY=1080 -NoSteam -NoScreenMessages"
if exist "%CD%\Torrid.uproject" if exist "%UEBIN%" (
  start "" "%UEBIN%" "%CD%\Torrid.uproject" -game %LOOK% -NoP4 -NoLiveCoding -NoSplash -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=7,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=7" "-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0" "-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)" "-LocalDataCachePath=%CD%\Saved\HandPreviewCache" "-ini:Engine:[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192"
  exit /b 0
)
echo This build needs the local Torrid project and Unreal Editor 5.9. Set UE_ROOT for a custom install.
pause
exit /b 1
