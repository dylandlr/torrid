@echo off
setlocal
set "HERE=%~dp0"
for %%I in ("%HERE%..\..") do set "ROOT=%%~fI"
if not defined UE_ROOT set "UE_ROOT=C:\Program Files\Epic Games\UE_5.9"
if not exist "%ROOT%\Torrid.uproject" goto unavailable
if not exist "%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" goto unavailable
set "RES=-ResX=1920 -ResY=1080"
if /I "%~1"=="4K" set "RES=-ResX=3840 -ResY=2160 -ForceRes"
set "TEST="
if /I "%~2"=="timedtest" set "TEST=-NoSound -RenderOffscreen -Unattended -NoGamepad -Seconds=6 -NoSplash"
"%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe" "%ROOT%\Torrid.uproject" -game -DisablePlugins=ModelContextProtocol -AshStairs -HandsStudy -Rigger -Weave -Iris -Livery -Loom -Kohl -Sable -Enamel -Silk -Umber -Wick -Glaze -Patina -Sienna -Ochre -RiggerEdition=Marl -WideCity -windowed %RES% -NoSteam -NoScreenMessages -NoP4 -NoLiveCoding "-UserDir=%ROOT%\Saved\Studio\Pavement\Player" "-AbsLog=%ROOT%\Saved\Studio\Pavement\WalkVey.log" "-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)" "-LocalDataCachePath=%ROOT%\Saved\HandPreviewCache" "-ini:Engine:[SystemSettings]:r.PSOPrecaching=0" "-ini:Engine:[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0" -asynctexturecompilation=0 -asyncskeletalmeshcompilation=0 "-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False" "-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100" %TEST%
exit /b %ERRORLEVEL%
:unavailable
echo The local Unreal 5.9 editor and the main project are required.
pause
exit /b 1
