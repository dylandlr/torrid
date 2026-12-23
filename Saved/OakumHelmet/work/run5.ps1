$W='C:\Users\delar\Documents\ChatGPT\torrid-oakum\Saved\OakumHelmet';$B='C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
function Run-One($name,$a,$sec){ $p=Start-Process -FilePath $B -ArgumentList $a -PassThru -WindowStyle Hidden -RedirectStandardOutput "$W\work\$name.log" -RedirectStandardError "$W\work\$name.err"; if(-not $p.WaitForExit($sec*1000)){ Stop-Process -Id $p.Id -Force; "$name KILLED" }; "{0} done {1}" -f $name,(Get-Date).ToUniversalTime().ToString('HH:mm:ss') }
$c=@('--factory-startup','--disable-autoexec','--python-exit-code','1')
Run-One 'fit5' (@('-b',"`"$W\OakumLeather_src.blend`"")+$c+@('-P',"`"$W\fit5_oakum.py`"",'--',"`"$W\work\t1_fix.blend`"","`"$W\work\face.json`"",'C2',"`"$W\work\Helmet_fit5C2.blend`"")) 600
Run-One 'views5' (@('-b',"`"$W\work\Helmet_fit5C2.blend`"")+$c+@('-P',"`"$W\fit3_views.py`"",'--',"`"$W\round_fit5`"","`"$W\work\face.json`"",'C2')) 600
Run-One 'cut5' (@('-b',"`"$W\work\Helmet_fit5C2.blend`"")+$c+@('-P',"`"$W\cutaway.py`"",'--',"`"$W\round_cutC2`"","`"$W\work\face.json`"")) 600
