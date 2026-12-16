"""Mirror Unreal's reported cook counters while a live packager is writing the log."""
import re,time,studio
p=studio.S/'Pavement/NineWindows.log'
prev=None;last=time.monotonic()
while time.monotonic()-last<100:
    t=p.read_text(encoding='utf-8-sig',errors='replace')
    if any(s in t for s in ('BUILD SUCCESSFUL','AutomationTool exiting','BUILD FAILED')):break
    if 'STAGE COMMAND STARTED' in t:
        studio.job('Unreal','Nine Wells / staging','Packing the new Windows game.','running')
        break
    a=re.findall(r'Cooked packages (\d+) Packages Remain (\d+) Total (\d+)',t)
    if a and a[-1]!=prev:
        prev=a[-1];last=time.monotonic()
        n,left,total=prev
        studio.job('Unreal','Nine Wells / cooking',f'{n} of {total} Unreal packages cooked. {left} remaining.','running',int(n),int(total))
    time.sleep(2)
