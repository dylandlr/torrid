$W='C:\Users\delar\Documents\ChatGPT\torrid-oakum\Saved\OakumHelmet';$B='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
function Run-One($name,$a,$sec){ $p=Start-Process -FilePath $B -ArgumentList $a -PassThru -WindowStyle Hidden -RedirectStandardOutput "$W\work\$name.log" -RedirectStandardError "$W\work\$name.err"; "{0} pid {1} {2}" -f $name,$p.Id,(Get-Date).ToUniversalTime().ToString('HH:mm:ss'); if(-not $p.WaitForExit($sec*1000)){ Stop-Process -Id $p.Id -Force; "$name KILLED after $sec s" }; "{0} done {1} exit {2}" -f $name,(Get-Date).ToUniversalTime().ToString('HH:mm:ss'),$p.ExitCode }
$c=@('--factory-startup','--disable-autoexec','--python-exit-code','1')
foreach($v in 'A','B'){
  Run-One "fit3$v" (@('-b',"`"$W\OakumLeather_src.blend`"")+$c+@('-P',"`"$W\fit3_oakum.py`"",'--',"`"$W\work\t1_fix.blend`"","`"$W\work\face.json`"",$v,"`"$W\work\Helmet_fit3$v.blend`"")) 1500
  Run-One "views3$v" (@('-b',"`"$W\work\Helmet_fit3$v.blend`"")+$c+@('-P',"`"$W\fit3_views.py`"",'--',"`"$W\round_fit3`"","`"$W\work\face.json`"",$v)) 900 }
