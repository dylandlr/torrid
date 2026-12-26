"""Speed and stability of Play Torrid as it starts now against the same launch with the new Oakum outfit.

python -B Tools/OakumMotion/PlaySpeed.py [--runs now,oakum,oakum,now] [--check]
A run may add one trial setting. now+nospread builds each detailed city block in one frame instead of in steps;
now+nostock puts shop shelves back in the block's own mesh; now+nospread+nostock does both, as the game did before; +nomachine loads the porter's machine in one frame, as the game did before; +gclog has the engine log what its memory clean-ups do; +shots takes pictures on the route into the run's Game folder and is not a timing; +shots+porter films the porter's machine from close by instead; +notextures leaves out the texture request made when a machine loads (a test, not a setting to keep); +nostepmaps brings a machine's textures in all at once when it loads, as the game did before; +nopython starts Unreal without its Python plugin, which may lengthen every memory clean-up; +tape plays the sound and records the walk to Screenshots/CityTape.wav, and is not a timing; +newsounds plays the city's sound bank (Docs/Sound); +soundwalk walks past a test sound instead, for Tools/soundbank/walk.py, and is not a timing; +speakers or +headphones says what the sound is made for instead of asking Windows; now+one builds one city block a frame instead of two. Compare now,now+nospread,now+nospread,now.
Each run opens on the title page, enters the city with M and walks the same 60 second route (Source/Torrid/PlaySpeed.inl)
at 1600x900, without captures or sound. Only the outfit's options differ. After the timed part it leaves the city, enters it
again and checks that the character is still there. Writes Saved/OakumMotion/<tag>/Speed.json.
"""
import argparse,csv,json,math,os,re,shutil,statistics,subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path
PROJECT=Path(__file__).resolve().parents[2]
STUCK=83312   # an editor left over from an earlier crash; it holds one CPU core until Windows restarts
# Exactly what Play Torrid would add. No -WideCity or -AshStairs: the game keeps its title page.
OUTFIT=['-HandsStudy','-Rigger','-Weave','-RiggerEdition=OakumLeather','-ClockHelmet']
TRIALS={'one':['-BlocksPerFrame=1'],'nospread':['-NoSpreadBlocks'],'nostock':['-NoOwnStock'],'nomachine':['-NoSpreadMachine'],'gclog':['-ini:Engine:[Core.Log]:LogGarbage=Verbose'],'shots':['-PlaySpeedShots'],'porter':['-PlaySpeedPorter'],'notextures':['-NoMachineTextures'],'noquick':['-NoQuickCity'],'nolate':['-NoLateWards'],'nopython':['-DisablePython'],'nostepmaps':['-NoStepMachineTextures']}
def options(name):
    outfit,*trials=name.split('+')
    return (OUTFIT if outfit=='oakum' else ['-VeyStreets'] if outfit=='streets' else [])+[x for t in trials for x in TRIALS[t]]
# The sound tests. None of them is a timing.
TRIALS.update({'tape':['-CityTape'],'newsounds':['-NewSounds'],'soundwalk':['-CityTape','-NewSounds','-SoundWalk'],
    'speakers':['-SoundOut=Speakers'],'headphones':['-SoundOut=Headphones']})
def command(name,user,log):
    exe=Path(os.getenv('UE_ROOT','C:/Program Files/Epic Games/UE_5.9'))/'Engine/Binaries/Win64/UnrealEditor.exe'
    same=['-PlaySpeed','-windowed','-ResX=1600','-ResY=900','-ForceRes','-RenderOffscreen','-Unattended','-NoSound','-NoSplash','-NoLiveCoding','-NoP4',
        '-NoSteam','-NoScreenMessages','-NoGamepad','-NoCrashDialog','-NoAnalytics','-DisablePlugins=ModelContextProtocol,XInputDevice',
        '-ini:EditorPerProjectUserSettings:[/Script/ModelContextProtocol.ModelContextProtocolSettings]:bAutoStartServer=False',
        '-asynctexturecompilation=0','-asyncskeletalmeshcompilation=0',
        '-ini:Engine:[SystemSettings]:r.PSOPrecaching=0,[SystemSettings]:r.ShaderCompiler.JobCacheDDC=0,[SystemSettings]:r.Streaming.MaxTempMemoryAllowed=192',
        '-DDC=(InstalledEnginePak,ZenLocal(ReadOnly=true),Local)','-LocalDataCachePath='+str(PROJECT/'Saved/HandPreviewCache'),
        '-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100,r.VSync 0,t.MaxFPS 0','-UserDir='+str(user),'-Abslog='+str(log)]
    own=options(name)
    if '-CityTape' in own:same.remove('-NoSound')
    return [str(exe),str(PROJECT/'Torrid.uproject'),'-game',*own,*same]
def cpu(pid):
    r=subprocess.run(['powershell','-NoProfile','-Command',f'(Get-Process -Id {pid} -ErrorAction SilentlyContinue).TotalProcessorTime.TotalSeconds'],capture_output=True,text=True)
    return float(r.stdout) if r.stdout.strip() else None
def rank(v,q):return round(v[max(0,math.ceil(q*len(v))-1)],3)
def times(rows):
    out={'frames':len(rows)}
    wall=[float(r['frame_ms']) for r in rows]
    out['frames_over_ms']={str(k):sum(x>k for x in wall) for k in (8.33,16.67,33.33,50)}
    out['slowest']=[[round(float(r['seconds']),2),round(float(r['frame_ms']),1)] for r in sorted(rows,key=lambda r:-float(r['frame_ms']))[:12]]
    for key in ('frame_ms','game_ms','render_ms','gpu_ms'):
        v=sorted(float(r[key]) for r in rows)
        out[key]=dict(average=round(statistics.fmean(v),3),median=rank(v,.5),p95=rank(v,.95),p99=rank(v,.99),worst=round(v[-1],3))
    return out
def read(name,folder,code,busy):
    log=(folder/'Torrid.log').read_text(errors='replace')
    out=dict(run=name,exit=code,complete='PLAYSPEED complete' in log,stuck_editor_cpu_seconds=busy)
    bad=[x.split(']')[-1].strip()[:220] for x in log.splitlines() if re.search(r'\bError: |Ensure condition failed|Fatal error|Failed to compile Material|missing usage flag',x)]
    out['errors']=len(bad);out['error_lines']=list(dict.fromkeys(bad))[:20]
    wait=re.search(r'PLAYSPEED start waited ([\d.]+) shader jobs (\d+)',log)
    if wait:out['waited'],out['shader_jobs_at_start']=float(wait[1]),int(wait[2])
    if (entry:=re.search(r'PLAYSPEED entry longest frame (\d+) ms',log)):out['city_entry_longest_ms']=int(entry[1])
    out['city_files_ms']={m[0]:int(m[1]) for m in re.findall(r'TORRID CITY FILE Models/(\w+)\.tide took (\d+) ms',log)}
    marks=[tuple(map(float,m)) for m in re.findall(r'PLAYSPEED mark (\d+) x (\S+) y (\S+) yaw (\S+) view (\d) used_mb (\d+) peak_mb (\d+)',log)]
    out['route']=[m[:4] for m in marks]
    if marks:out['memory_mb']=dict(start=marks[0][5],end=marks[-1][5],highest=max(m[5] for m in marks),peak_with_loading=marks[-1][6])
    out['checks']={m[0]:dict(ok=m[1]=='1',city=m[2]=='1',title=m[3]=='1',view=int(m[4]),body=int(m[5]),helmet=int(m[6])) for m in
        re.findall(r'PLAYSPEED check (\w+) ok (\d) city (\d) title (\d) view (\d) body (\d+) helmet (\d+)',log)}
    out['stable']=out['complete'] and len(out['checks'])==5 and all(c['ok'] for c in out['checks'].values())
    built=[tuple(map(float,m)) for m in re.findall(r'PLAYSPEED block (-?\d+) (-?\d+) lod (\d) away (\d+) triangles (\d+) ms ([\d.]+)',log)]
    out['blocks']={f'lod{k}':dict(built=len(v),average_ms=round(statistics.fmean(v),2),worst_ms=max(v)) for k in (0,1,2) if (v:=[b[5] for b in built if b[2]==k])}
    parts='retire shape sections register parts'.split()
    out['slow_blocks']=[dict(zip(['lod','away','triangles','ms']+parts+['lights','exhibits'],map(float,m))) for m in re.findall(r'PLAYSPEED block -?\d+ -?\d+ lod (\d) away (\d+) triangles (\d+) ms ([\d.]+) '+' '.join(k+r' ([\d.]+)' for k in parts)+r' lights (\d+) exhibits (\d+)',log) if float(m[3])>5]
    steps=[(int(a),int(b),int(c),float(d)) for a,b,c,d in re.findall(r'PLAYSPEED spread (-?\d+) (-?\d+) step (\d) ms ([\d.]+)',log)]
    out['spread']={k:dict(steps=len(v),total_ms=round(sum(v),2),worst_ms=max(v)) for i,k in enumerate('ground houses pieces swap parts'.split()) if (v:=[x[3] for x in steps if x[2]==i])}
    out['spread_slowest']=[x for x in sorted(steps,key=lambda x:-x[3])[:12]]
    out['spread_blocks']=len({x[:2] for x in steps})
    clock=re.search(r'PLAYSPEED start .* clock ([\d.]+)',log)
    if clock:
        shelves=[(round(float(m[0])-float(clock[1]),2),*map(int,m[1:])) for m in re.findall(r'PLAYSPEED restock clock ([\d.]+) site -?\d+ -?\d+ lod (\d) block triangles (\d+) shelf triangles (\d+)',log)]
        out['restock_seconds_lod_block_shelf']=[x for x in shelves if 0<=x[0]<=77]
    if clock:
        near=[(round(float(m[0])-float(clock[1]),1),int(m[1]),float(m[2]),float(m[3])) for m in re.findall(r'PLAYSPEED shelves clock ([\d.]+) full (\d+) nearest full ([\d.]+) nearest plain ([\d.]+)',log)]
        near=[x for x in near if 0<=x[0]<=77]
        # Seconds after 60 are the untimed way back to the start. The shelves there must have turned plain on the route and
        # full again on the way back, and none may be plain within 24 m at any time.
        if near:
            fewest=min(range(len(near)),key=lambda i:near[i][1])
            turned=max(x[1] for x in near[fewest:])>near[fewest][1] and near[fewest][1]<near[0][1]
            back=near[-1][0]>=75 and near[-1][2]<=near[0][2]+1
            out['shelves']=dict(ok=turned and back and min(x[3] for x in near)>=24,turned_full=turned,back_at_start=back,
                nearest_plain_m=min(x[3] for x in near),seconds_full_nearestfull_nearestplain=near)
    if clock:
        machine=[(round(float(m[0])-float(clock[1]),2),int(m[1]),float(m[2])) for m in re.findall(r'PLAYSPEED machine clock ([\d.]+) part \d+ of \d+ points (\d+) ms ([\d.]+)',log)]
        if machine:out['machine_second_points_ms']=machine
        maps=[(round(float(m[0])-float(clock[1]),2),m[1],int(m[2]),int(m[3])) for m in re.findall(r'PLAYSPEED map clock ([\d.]+) (\S+) has (\d+) of (\d+)',log)]
        if maps:out['map_second_name_had_of']=maps
    # Reported as they stand: the engine's own lines.
    if (lines:=[x[:240] for x in log.splitlines() if 'LogGarbage' in x]):out['garbage_log']=lines[-60:]
    out['tape']=next((x.split('CITYTAPE ')[1] for x in log.splitlines() if 'CITYTAPE saved' in x),None)
    out['headphones']=re.findall(r'TORRID SOUND OUT (.*)',log)
    if (walk:=re.findall(r'TORRID SOUNDWALK (.*)',log)):out['sound_walk']=walk
    out['missing_sounds']=sorted(set(re.findall(r'TORRID BANK (\w+) is not installed',log)))
    out['bank_sounds']=dict(sorted(Counter(re.findall(r'TORRID BANK (?:play|bed) (\w+)',log)).items()))
    out['gc_at']=[float(x) for x in re.findall(r'PLAYSPEED gc at ([\d.]+)',log)]
    out['worst_build_frame_ms']=max((float(x) for x in re.findall(r'PLAYSPEED blocks \d+ of \d+ ms ([\d.]+)',log)),default=None)
    files=list(folder.rglob('PlaySpeed.csv'))
    if files:
        rows=list(csv.DictReader(files[0].open()))
        out['all']=times(rows)
        out['first_40s']=times([r for r in rows if float(r['seconds'])<40]);out['last_20s']=times([r for r in rows if float(r['seconds'])>=40])
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--runs',default='now,oakum,oakum,now',help='now or oakum, each with +nospread, +nostock, +nomachine, +gclog, +shots, +porter, +notextures, +nostepmaps, +nopython, +noquick, +nolate or +one if wanted, separated by commas')
    p.add_argument('--min-free',type=int,default=40,metavar='GIB',help='stop before a run that finds less free space than this; 40 unless dyl allows less for now, never under 33')
    p.add_argument('--check',action='store_true',help='print the commands and start nothing')
    a=p.parse_args();names=a.runs.split(',')
    if a.min_free<33:p.error('--min-free is 33 or more')
    for n in names:
        outfit,*trials=n.split('+')
        if outfit not in ('now','oakum') or set(trials)-set(TRIALS):p.error('runs are now or oakum, with +'+' or +'.join(TRIALS))
    dest=PROJECT/'Saved/OakumMotion'/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-speed')
    if a.check:
        for n in names:print(n,subprocess.list2cmdline(command(n,dest/'Game',dest/'Torrid.log')),'\n')
        return
    result=dict(resolution='1600x900',note='Editor -game, offscreen, no sound, no frame cap. Not the packaged game.',runs=[])
    for i,n in enumerate(names,1):
        if shutil.disk_usage(PROJECT).free<a.min_free*2**30:raise SystemExit('Less than %d GiB free: stopped before run %d'%(a.min_free,i))
        folder=dest/f'{i}-{n}';(folder/'Game').mkdir(parents=True)
        before=cpu(STUCK);print('Running',n,folder,flush=True)
        try:code=subprocess.run(command(n,folder/'Game',folder/'Torrid.log'),cwd=PROJECT,timeout=900,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
        except subprocess.TimeoutExpired:code='timeout'
        after=cpu(STUCK)
        r=read(n,folder,code,None if before is None or after is None else round(after-before,1));result['runs'].append(r)
        (dest/'Speed.json').write_text(json.dumps(result,indent=1))
        if 'all' in r:print(n,'frame ms',r['all']['frame_ms'],'over',r['all']['frames_over_ms'],'memory',r.get('memory_mb'),'errors',r['errors'],'stable',r['stable'],'shelves ok',r.get('shelves',{}).get('ok'),flush=True)
    good=[r for r in result['runs'] if r['complete'] and r['route']]
    if len(good)>1:
        base=good[0]['route']
        result['route_gap_m']=[round(max(math.dist(a[1:3],b[1:3]) for a,b in zip(base,r['route'])),2) for r in good]
        (dest/'Speed.json').write_text(json.dumps(result,indent=1))
    print('route gap in metres',result.get('route_gap_m'),dest)
    for n in dict.fromkeys(names):
        both=[r['all']['frame_ms'] for r in good if r['run']==n and 'all' in r]
        if both:print(n,{k:round(statistics.fmean(b[k] for b in both),2) for k in ('average','p95','p99')},'mean of',len(both),'runs')
    if len(good)!=len(names):raise SystemExit('A run did not finish')
if __name__=='__main__':main()
