"""Film the five-minute Old Chimes benchmark route from the editor launcher and keep its per-stop checks.

python -B Tools/moth_bench.py <Phase> [--night] [--windows=<Edition>]   (MOTH_BENCH_EXTRA='-WetStreets' adds game flags)
Encodes Saved/Studio/Westgate/Bench/<Phase>.mp4 at 12 fps from piped frames (each frame is
deleted once encoded, except one still per stop), writes Docs/Spindle/Bench<Phase>.json and
Docs/Spindle/Bench<Phase><Stop>.webp. --run=<Name> keeps the run log and the record, with run.json
(commit, dirty paths, build, engine, times, contention, digests), in Docs/Spindle/Logs/<Name>/.
"""
import os,sys,re,time,json,hashlib,shutil,subprocess,tempfile
from pathlib import Path
from PIL import Image
import studio,run_manifest
from movies import executable
R=studio.R
RATE,SECONDS=12,300
STOPS=['Tram','Row','Orso','Cart','Pear','Pottery','Instruments','Tap','Skyline']
def run(phase):
    assert phase in ('Morning','Midday','Evening')
    edition=next((a.split('=')[1] for a in sys.argv if a.startswith('--windows=')),None)
    stem=f'Bench{phase}{edition or ""}'  # not 'name': the stills loop below uses that for each stop
    with run_manifest.Run('Tools/moth_bench.py',keep=[stem+'.log',stem+'.json']) as m:
        # Bound like market_day.py and porter_block.py, so the gate can read the bench's log as evidence of this source.
        m.bind('packaged' if edition else 'editor');bench(phase,edition,stem,m)
def bench(phase,edition,stem,m):
    night='--night' in sys.argv
    out=studio.S/'Westgate/Bench'/(edition or '')
    out.mkdir(parents=True,exist_ok=True)
    film=out/f'{phase}.mp4'
    docs=R/'Docs/Spindle'
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=root/'Engine/Binaries/Win64/UnrealEditor.exe'
    assert shutil.disk_usage(R).free>3*1024**3,'Need room for the frame pipe'
    with tempfile.TemporaryDirectory(dir=R/'Saved',prefix=f'Bench{phase}_') as folder,m.keeping(Path(folder)/'Run.log',stem+'.log'):
        dest=Path(folder)
        log=dest/'Run.log'
        if edition:
            exe=R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe'
            cmd=[str(exe)]
        else:cmd=[str(exe),str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False']
        cmd+=['-AshStairs','-WideCity','-SpindleCheck','-SpindleBench','-GuildAudit','-NoSteam','-NoScreenMessages','-RenderOffscreen','-windowed',
             '-ResX=1280','-ResY=720','-ForceRes','-unattended','-AudioMixer','-AudioMixerPlatform=AudioMixerNull','-NoSplash','-NoLiveCoding','-NoP4',
             '-usefixedtimestep',f'-fps={RATE}','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(dest),
             '-Abslog='+str(log),'-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0','-ExecCmds=r.DynamicRes.OperationMode 0,r.ScreenPercentage 100']
        cmd+=['-MarketPhase='+phase]  # fixed for a deterministic film; the clock still runs in play
        if night:cmd+=['-MarketNight']
        cmd+=os.environ.get('MOTH_BENCH_EXTRA','').split()  # extra game flags for a one-off variant, e.g. -WetStreets
        m.module(exe if edition else R/'Binaries/Win64/UnrealEditor-Torrid.dll');m.launch(cmd)
        seq=dest/'Saved/Screenshots'
        total=RATE*SECONDS
        frames=[seq/('Bench%05d.png'%i) for i in range(total)]
        stop=time.monotonic()+3600
        enc=[str(executable()),'-v','error','-nostdin','-y','-framerate',str(RATE),'-f','image2pipe','-vcodec','png','-i','pipe:0',
             '-threads','4','-c:v','libx264','-pix_fmt','yuv420p','-crf','21','-preset','fast','-movflags','+faststart',str(film)]
        with subprocess.Popen(enc,stdin=subprocess.PIPE) as encoder:
            with subprocess.Popen(cmd,cwd=exe.parent if edition else R,creationflags=subprocess.CREATE_NO_WINDOW) as play:
                m.own(play.pid)
                try:
                    for i,path in enumerate(frames):
                        while play.poll() is None and (i+3>=len(frames) or not frames[i+3].exists()):
                            if time.monotonic()>stop:raise TimeoutError(path.name)
                            time.sleep(.05)
                        if not path.exists():break
                        src=path.read_bytes()
                        assert src.endswith(bytes.fromhex('49454e44ae426082')),path.name
                        encoder.stdin.write(src)
                        path.unlink()
                    encoder.stdin.close()
                    if play.wait(timeout=60):raise RuntimeError('Unreal benchmark failed')
                    if encoder.wait(timeout=90):raise RuntimeError('Encoder failed')
                finally:
                    if play.poll() is None:play.terminate()
                    if encoder.poll() is None:encoder.terminate()
        text=log.read_text(errors='replace')
        report=re.findall(r'BENCH stop (\d+) (.+?) frame (\d+) stand (\d) counter (\d) prompt (\d) receipts (\d) maps (\d+)/(\d+) vendors (\d+)/(\d+) fallback (\d+) ms ([\d.]+) p95 ([\d.]+) notice (.*)',text)
        done=re.search(r'BENCH complete frames (\d+) receipts (\d)',text)
        assert done and 'BENCH fail' not in text,(done,re.findall('BENCH fail.*',text))
        errors=[l[:240] for l in text.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error|Failed to compile Material',l) and 'httpserver' not in l]
        assert not errors,errors[:3]
    # Stills: decode one frame per stop out of the finished film.
    stops=[]
    for s in report:
        index=int(s[0]);name=STOPS[index]
        still=docs/f'Bench{phase}{name}{edition or ""}.webp'
        at=(int(s[2])-1)/RATE-3. if index else 6.
        subprocess.run([str(executable()),'-loglevel','error','-nostdin','-y','-ss',f'{max(at,0):.2f}','-i',str(film),'-frames:v','1',str(still.with_suffix('.png'))],check=True)
        with Image.open(still.with_suffix('.png')) as im:im.convert('RGB').save(still,quality=92,method=5)
        still.with_suffix('.png').unlink()
        stops.append(dict(index=index,name=s[1],frame=int(s[2]),stand=s[3]=='1',counterSolid=s[4]=='1',prompt=s[5]=='1',receipts=int(s[6]),
            mapsResident=int(s[7]),maps=int(s[8]),vendorResident=int(s[9]),vendorMaps=int(s[10]),fallback=int(s[11]),meanMs=float(s[12]),p95Ms=float(s[13]),notice=s[14].strip(),still=still.name))
    audio={int(m[1]):m[2].strip() for m in re.finditer(r'BENCH audio (\d+) (.*)',text)}
    mixer={int(m[1]):dict(buffers=int(m[2]),rmsLeft=float(m[3]),rmsRight=float(m[4])) for m in re.finditer(r'BENCH mixer (\d+) buffers (\d+) rms ([\d.]+) ([\d.]+)',text)}
    starts=re.findall(r'MARKET audio start (\S+) level ([\d.]+) (?:spatial|machine) (\d) at ([\d.]+) s',text)
    for s in stops:s['audio']=audio.get(s['index'],'');s['mixer']=mixer.get(s['index'])
    duck=re.search(r'BENCH duck score ([\d.]+) with ([\d.]+) loops ([\d.]+) margin (-?[\d.]+) dB',text)
    duckRecord=dict(scoreOnly=float(duck[1]),withLoops=float(duck[2]),loops=float(duck[3]),marginDb=float(duck[4])) if duck else None
    # Since the interleaved duck reading (Docs/Spindle.md) it interleaves four mixes over a span (Benchmark.inl): score and loops are each isolated
    # from the rest, and withLoops is the whole mix as heard. Older logs carry the two-window reading instead.
    rest=re.search(r'BENCH duck rest ([\d.]+) margin over score and rest (-?[\d.]+) dB span ([\d.]+) s seconds ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)',text)
    if duckRecord and rest:duckRecord.update(rest=float(rest[1]),marginOverScoreAndRestDb=float(rest[2]),spanSeconds=float(rest[3]),
        mixSeconds=dict(rest=float(rest[4]),score=float(rest[5]),loops=float(rest[6]),all=float(rest[7])))
    window=re.search(r'BENCH duck depth ([\d.]+) strikes (\d+) (\d+) (\d+) (\d+) lifts (\d+) (\d+) (\d+) (\d+) speech (\d+) porter (\d+) frames',text)
    if duckRecord and window:duckRecord.update(depth=float(window[1]),strikes=[int(window[i]) for i in range(2,6)],lifts=[int(window[i]) for i in range(6,10)],
        speechFrames=int(window[10]),porterFrames=int(window[11]))
    old=re.search(r'BENCH duck depth ([\d.]+) strikes score (\d+) with (\d+)',text)
    if duckRecord and old:duckRecord.update(depth=float(old[1]),strikesScore=int(old[2]),strikesWith=int(old[3]))
    duckShort=re.findall(r'BENCH duck short: mix (\d) heard ([\d.]+) s',text)
    if duckRecord and duckShort:duckRecord['short']=[dict(mix=int(m),seconds=float(t)) for m,t in duckShort]
    uneven=re.search(r'BENCH duck uneven: strikes and lift cues (\d+) (\d+) (\d+) in the rest, score and loops mixes',text)
    if duckRecord and uneven:duckRecord['uneven']=[int(uneven[i]) for i in range(1,4)]
    exchange=[m.group(1) for m in re.finditer(r'MOTH exchange (.+)',text)]
    # The Morning bench's own porter lines (Benchmark.inl): her seating held and released, each stage she reached with
    # the frame and stop, and whether the Ice cart stop framed the ice being set down.
    porter=[m.group(1).strip() for m in re.finditer(r'BENCH porter (.+)',text)]
    towers=[m.group(0) for m in re.finditer(r'BENCH towers \d+ live \d+ strikes \d+ hoists \d+ wind [-\d.]+',text)]
    record=dict(phase=phase,night=night,frames=int(done[1]),receipts=int(done[2]),seconds=SECONDS,rate=RATE,stops=stops,audioStarts=starts,duck=duckRecord,exchange=exchange,porter=porter,towers=towers,
        film=str(film.relative_to(R)).replace('\\','/'),filmBytes=film.stat().st_size,filmSha=hashlib.sha256(film.read_bytes()).hexdigest(),
        module=hashlib.sha256((exe if edition else R/'Binaries/Win64/UnrealEditor-Torrid.dll').read_bytes()).hexdigest())
    record['edition']=edition
    studio.write(docs/f'{stem}.json',json.dumps(record,indent=1)+'\n')
    m.wrote(docs/f'{stem}.json');m.keep(docs/f'{stem}.json')
    for s in stops:m.wrote(docs/s['still'])
    print(phase,done[1],done[2],[(s['name'],s['prompt'],s['mapsResident'],s['maps'],s['meanMs']) for s in stops],flush=True)
if __name__=='__main__':run(sys.argv[1])
