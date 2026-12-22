# Score GLBs one at a time with Blender at Idle priority and 4 threads.
# Usage: run_low.ps1 -Jobs "cand|glb|renderdir|extrajson|render(0/1)" ...
param([string[]]$Jobs, [string]$Out = "Saved\TripoTest\scores.jsonl")
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
foreach ($j in $Jobs) {
    $c, $glb, $rd, $extra, $render = $j.Split('|')
    $env:TRIPO_NO_RENDER = $(if ($render -eq '1') { '0' } else { '1' })
    $log = "Saved\TripoTest\log_$c.txt"
    $argList = @('-b', '--factory-startup', '-t', '4', '-P', 'Saved\TripoTest\tools\score_glb.py', '--', $glb, $rd, $Out, $c, ($extra -replace '"', '\"'))
    $p = Start-Process -FilePath $blender -ArgumentList $argList -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    try { $p.PriorityClass = 'Idle' } catch {}
    $p.WaitForExit()
    $renders = (Select-String -Path $log -Pattern 'Saved:' -ErrorAction SilentlyContinue).Count
    $ok = [bool](Select-String -Path $log -Pattern '^SCORED' -Quiet)
    "$c scored=$ok renders=$renders exit=$($p.ExitCode)"
}
