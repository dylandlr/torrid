@echo off
setlocal
cd /d "%~dp0.."
set "UEBIN=C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
if defined UE_ROOT set "UEBIN=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
set "LOOK=-AshStairs -WideCity -HandsStudy -Rigger -Weave -RiggerEdition=OakumLeather -windowed -ResX=1920 -ResY=1080 -NoSteam -NoScreenMessages"
if exist "%CD%\Torrid.uproject" if exist "%UEBIN%" (
  start "" "%UEBIN%" "%CD%\Torrid.uproject" -game %LOOK% -NoP4 -NoLiveCoding -NoSplash -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False,[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=7,[DevOptions.Shaders]:NumUnusedShaderCompilingThreadsDuringGame=7" "-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0" "-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)" "-LocalDataCachePath=%CD%\Saved\HandPreviewCache" "-ini:Engine:[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192"
  exit /b 0
)
if exist "%~dp0Torrid.exe" (
  start "" "%~dp0Torrid.exe" %LOOK%
  exit /b 0
)
if exist "%CD%\Torrid.exe" (
  start "" "%CD%\Torrid.exe" %LOOK%
  exit /b 0
)
echo This launcher needs Torrid with OakumLeather assets or an Unreal Engine 5.9 project checkout.
pause
exit /b 1
