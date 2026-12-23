# One Blender at a time, BelowNormal, hard stop at the deadline (UTC). Usage: window.ps1 <deadlineHHmm>
param([string]$Deadline='03:58')
$W='C:\Users\delar\Documents\ChatGPT\torrid-oakum\Saved\OakumHelmet';$B='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$dl=[datetime]::SpecifyKind([datetime]::ParseExact((Get-Date).ToUniversalTime().ToString('yyyy-MM-dd')+' '+$Deadline,'yyyy-MM-dd HH:mm',$null),'Utc')
function Run-Step($name,$args2){
  $left=($dl-(Get-Date).ToUniversalTime()).TotalSeconds-45
  if($left -lt 60){ "$name SKIPPED: only $([int]$left)s left"; return $false }
  $p=Start-Process -FilePath $B -ArgumentList $args2 -PassThru -WindowStyle Hidden -RedirectStandardOutput "$W\work\$name.log" -RedirectStandardError "$W\work\$name.err"
  $p.PriorityClass='BelowNormal'; "{0} started pid {1} at {2}, budget {3}s" -f $name,$p.Id,(Get-Date).ToUniversalTime().ToString('HH:mm:ss'),[int]$left
  if(-not $p.WaitForExit([int]($left*1000))){ Stop-Process -Id $p.Id -Force; "$name KILLED at deadline"; return $false }
  "{0} finished at {1} exit {2}" -f $name,(Get-Date).ToUniversalTime().ToString('HH:mm:ss'),$p.ExitCode; return $true }
$com=@('-t','4','--factory-startup','--disable-autoexec','--python-exit-code','1')
if(Run-Step 'fit2c' (@('-b',"`"$W\OakumLeather_src.blend`"")+$com+@('-P',"`"$W\fit2_oakum.py`"",'--',"`"$W\work\t1_fix.blend`"","`"$W\work\Helmet_fit2.blend`"","`"$W\export`"","`"$W\work\face.json`""))){
  if(Run-Step 'views2c' (@('-b',"`"$W\work\Helmet_fit2.blend`"")+$com+@('-P',"`"$W\fit2_views.py`"",'--',"`"$W\round_fit2`"","`"$W\work\face.json`""))){
    Run-Step 'collarc' (@('-b',"`"$W\work\Helmet_fit2.blend`"")+$com+@('-P',"`"$W\collar_check.py`"",'--',"`"$W\round_fit2\collar`"")) | Out-Null } }
"window done at {0}; blender running: {1}" -f (Get-Date).ToUniversalTime().ToString('HH:mm:ss'),((Get-Process blender -ErrorAction SilentlyContinue | Measure-Object).Count)
