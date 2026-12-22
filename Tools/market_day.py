"""Hold the player at Old Chimes through one unswitched market day and keep its log (CH-11, SY-06).

python -B Tools/market_day.py [--run=<Name>] [--seconds=600] [--windows=<Edition>] [--gap=10] [--allow-dirty] [--allow-stale]
python -B Tools/market_day.py --read=<log>          (parse and check an existing log; writes nothing)
Launches the editor -game (or Builds/<Edition>/Windows/Torrid/Binaries/Win64/Torrid.exe) with -SpindleCheck
-MarketDayTest and no -MarketPhase (MarketDay.inl): the player stands still on the Tram 02 approach, sixteen metres up
the row from Orso's counter, on the free clock, from the market's opening for --seconds (at least 500), with no pause
or menu. Writes Docs/Spindle/Logs/<Run>/MarketDay.log and MarketDay.json with run.json (run_manifest.py, with the
build, files and outputs the gate binds a run folder by).

The log must show, strictly: the day opening at midday and turning to evening at 240 s and to morning at 480 s, each
a whole 'MOTH market <phase>' line, engine-stamped at least 239 s after the one before; at each turn the three
charter keys (-12,4), (-12,3) and (-11,3) retired, built again and nothing else built or dropped; Orso's work picks in
each phase drawn only from that phase's set in TendMoth's Work table and different from the phase before; the story's
marks and harbour clock unchanged across each turn, no checkpoint written and no .sav file touched; and the longest
gap between the test's frames (a pause or a menu stops them) within --gap seconds.
"""
import os,sys,re,time,json,hashlib,shutil,subprocess,tempfile,calendar
from pathlib import Path
import run_manifest
R=Path(__file__).resolve().parents[1]
PHASES=('Morning','Midday','Evening')  # EMarketPhase's order (Spindle.inl), the index of TendMoth's Work rows
KEYS={(-12,4),(-12,3),(-11,3)}
DAY=720.
STAMP=r'^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]'
LEAD=r'^(?:\[[^\]\n]*\])*[ \t]*LogTemp:[ \t]*(?:Display|Error):[ \t]*'
FLOAT=r'-?\d+\.\d+'
PHASE='|'.join(PHASES)
# Each MARKETDAY kind and its keys, in the order the game writes them, with the value each must match.
KINDS={
    'begin':[('sha',r'[0-9a-f]{40}(?:\+dirty|\+unread)?|unknown'),('seconds',FLOAT),('clock',r'free|fixed'),('unattended',r'[01]'),('opened',FLOAT)],
    'stand':[('x',FLOAT),('y',FLOAT),('yaw',FLOAT),('phase',PHASE),('at',FLOAT)],
    'phase':[('i',r'\d+'),('phase',PHASE),('picks',r'\d+,\d+,\d+,\d+,\d+'),('greetings',r'\d+'),('reseats',r'\d+')],
    'turn':[('i',r'\d+'),('phase',PHASE),('at',FLOAT),('marks',r'\d+'),('marksafter',r'\d+'),('harbour',FLOAT),('harbourafter',FLOAT),('saves',r'\d+')],
    'work':[('i',r'\d+'),('phase',PHASE),('from',r'-?\d+'),('to',r'-?\d+'),('customer',r'[01]')],
    'complete':[('turns',r'\d+'),('seconds',FLOAT),('gap',FLOAT),('saves',r'\d+'),('frames',r'\d+')],
}
DAYLINE=re.compile(LEAD+r'MARKETDAY (\w+) ?(.*?)[ \t]*\r?$')
# The turn line as the gate reads it (aaa_gate.py unswitched_day): a whole line after the stamps and the category.
MARKET=re.compile(LEAD+r'MOTH market (.*?)[ \t]*\r?$')
TURN=re.compile(r'(%s)'%PHASE)
RETIRE=re.compile(r'retire (-?\d+),(-?\d+) (built|absent)')
REBUILT=re.compile(r'rebuilt (\d+) evicted (\d+)')
def value(v):
    if re.fullmatch(r'-?\d+',v):return int(v)
    if re.fullmatch(FLOAT,v):return float(v)
    return v
def stamp(line):
    m=re.match(STAMP,line)
    return calendar.timegm(tuple(int(x) for x in m.groups()[:6])+(0,0,0))+int(m[7])/1000. if m else None
def work_table():
    """TendMoth's Work[3][3] as written in Moth.inl: the three actions each phase picks from."""
    text=(R/'Source/Torrid/Moth.inl').read_text(encoding='utf-8')
    m=re.findall(r'const int Work\[3\]\[3\]=\{\{(\d),(\d),(\d)\},\{(\d),(\d),(\d)\},\{(\d),(\d),(\d)\}\};',text)
    assert len(m)==1,'one Work table in Moth.inl'
    v=[int(x) for x in m[0]]
    return {PHASES[k]:sorted(set(v[3*k:3*k+3])) for k in range(3)}
def parse(text):
    """Every MARKETDAY and 'MOTH market' line in order, strictly: a line of either kind that does not read exactly as
    one of the shapes above is an error. Returns (events, failures)."""
    out,fails=[],[]
    for n,line in enumerate(text.splitlines(),1):
        if 'MARKETDAY' in line:
            m=DAYLINE.match(line)
            assert m,f'line {n}: unreadable MARKETDAY line: {line[:200]}'
            kind,rest=m[1],m[2]
            if kind=='fail':fails.append(rest);continue
            assert kind in KINDS,f'line {n}: unknown kind {kind}'
            keys=KINDS[kind]
            g=re.fullmatch(' '.join(f'{k}=({v})' for k,v in keys),rest)
            assert g,f'line {n}: {kind} does not read as {[k for k,_ in keys]}: {rest[:200]}'
            out.append(dict(kind=kind,line=n,stamp=stamp(line),**{k:value(g[i+1]) for i,(k,_) in enumerate(keys)}))
        elif 'MOTH market' in line:
            m=MARKET.match(line)
            assert m,f'line {n}: unreadable MOTH market line: {line[:200]}'
            rest=m[1]
            if TURN.fullmatch(rest):out.append(dict(kind='market',line=n,stamp=stamp(line),phase=rest))
            elif RETIRE.fullmatch(rest):
                g=RETIRE.fullmatch(rest);out.append(dict(kind='retire',line=n,stamp=stamp(line),key=(int(g[1]),int(g[2])),built=g[3]=='built'))
            elif REBUILT.fullmatch(rest):
                g=REBUILT.fullmatch(rest);out.append(dict(kind='rebuilt',line=n,stamp=stamp(line),built=int(g[1]),evicted=int(g[2])))
            else:raise AssertionError(f'line {n}: MOTH market line of no known shape: {rest[:200]}')
    return out,fails
def judge(text,events,fails,work,gap_limit=10.,lag_limit=2.):
    """The day read from its events against CH-11 and SY-06: (summary, checks). Each check is (name, passed, detail)."""
    checks=[]
    def check(name,ok,detail=''):checks.append((name,bool(ok),detail))
    command=re.search(r'(?:LogInit: Command Line:|commandline=)(.*)',text)
    check('command line logged',command)
    check('no -MarketPhase anywhere in the log',not re.search(r'-MarketPhase\b',text))
    check('no -MarketNight',not re.search(r'-MarketNight\b',text))
    check('no MARKETDAY fail line',not fails,'; '.join(fails[:3]))
    one=lambda k:[e for e in events if e['kind']==k]
    begin,stand,done=one('begin'),one('stand'),one('complete')
    check('one begin, stand and complete line',len(begin)==len(stand)==len(done)==1,f'{len(begin)} {len(stand)} {len(done)}')
    if not (len(begin)==len(stand)==len(done)==1):return dict(),checks
    begin,stand,done=begin[0],stand[0],done[0]
    check('free clock',begin['clock']=='free')
    check('held at least 500 s after the market opened',done['seconds']>=500. and begin['seconds']>=500.,f"{done['seconds']:.2f} s")
    check(f'longest gap between frames within {gap_limit:g} s (no pause or menu)',done['gap']<=gap_limit,f"{done['gap']:.3f} s")
    # The turns, as the gate reads them: whole 'MOTH market <phase>' lines, stamped, Midday -> Evening -> Morning.
    market=[e for e in events if e['kind']=='market']
    first=next((i for i,e in enumerate(market) if e['phase']=='Midday' and e['line']<stand['line']),None)
    check('the day opens at midday before the stand',first is not None)
    if first is None:return dict(),checks
    day=market[first:]
    expect=['Midday','Evening','Morning','Midday','Evening','Morning'][:done['turns']+1]
    check('turns logged Midday, Evening, Morning in order',[e['phase'] for e in day]==expect and done['turns']>=2,f"{[e['phase'] for e in day]} turns {done['turns']}")
    check('every turn line engine-stamped',all(e['stamp'] is not None for e in day))
    spans=[int(b['stamp'])-int(a['stamp']) for a,b in zip(day,day[1:]) if a['stamp'] and b['stamp']]
    check('each turn at least MarketDay/3 - 1 s after the last (gate stamps, to the second)',spans and all(s>=DAY/3-1 for s in spans),f'{spans}')
    turns=one('turn')
    check('one MARKETDAY turn line a turn',[t['phase'] for t in turns]==expect[1:],f"{[t['phase'] for t in turns]}")
    lags=[round(t['at']-DAY/3*t['i'],2) for t in turns]
    check(f'turns at 240 s and 480 s from the opening, less than {lag_limit:g} s late',all(0.<=x<lag_limit for x in lags),f'{lags}')
    # Retired at each turn: the three charter keys, built, and nothing else built or dropped by the turn's stream.
    retires=[]
    for k,e in enumerate(day):
        nxt=day[k+1]['line'] if k+1<len(day) else 1<<60
        inside=[x for x in events if x['kind'] in ('retire','rebuilt') and e['line']<x['line']<nxt]
        rs=[x for x in inside if x['kind']=='retire']
        rb=[x for x in inside if x['kind']=='rebuilt']
        retires.append(dict(phase=e['phase'],keys=[list(x['key']) for x in rs],built=[x['built'] for x in rs],
                            rebuilt=rb[0]['built'] if rb else None,evicted=rb[0]['evicted'] if rb else None))
        if k==0:
            check('nothing retired when the day opens',not inside,f'{len(inside)} lines')
            continue
        lines=[x['kind'] for x in inside]
        check(f"{e['phase']} turn retires only (-12,4), (-12,3), (-11,3), all built",lines==['retire']*3+['rebuilt'] and {x['key'] for x in rs}==KEYS and all(x['built'] for x in rs),
              f"{[x['key'] for x in rs]}")
        check(f"{e['phase']} turn builds the three again and drops nothing",rb and rb[0]['built']==3 and rb[0]['evicted']==0,
              f"rebuilt {rb[0]['built']} evicted {rb[0]['evicted']}" if rb else 'no rebuilt line')
    stray=[x for x in events if x['kind'] in ('retire','rebuilt') and x['line']<day[0]['line']]
    check('no charter retired before the day opened',not stray)
    # Orso's action set: the picks the game counted in each phase, against the Work table, and changing at each turn.
    phases=one('phase')
    works=one('work')
    check('one phase summary a phase',[p['phase'] for p in phases]==expect,f"{[p['phase'] for p in phases]}")
    sets=[]
    for p in phases:
        picks=[int(x) for x in p['picks'].split(',')]
        seen=sorted(a for a,c in enumerate(picks) if c)
        mine=[w for w in works if w['i']==p['i']]
        counted=[sum(1 for w in mine if not w['customer'] and w['to']==a) for a in range(5)]
        sets.append(dict(phase=p['phase'],picks=picks,set=seen,code=work[p['phase']],greetings=p['greetings'],reseats=p['reseats']))
        check(f"{p['phase']} phase {p['i']}: work lines agree with its summary",counted==picks and sum(w['customer'] for w in mine)==p['greetings'],f'{counted} vs {picks}')
        check(f"{p['phase']} phase {p['i']}: picks only from TendMoth's {p['phase']} set {work[p['phase']]}",seen and set(seen)<=set(work[p['phase']]),f'{seen}')
    for a,b in zip(sets,sets[1:]):
        check(f"action set changes {a['phase']} -> {b['phase']}",a['set']!=b['set'],f"{a['set']} -> {b['set']}")
    # Story time and saves.
    for t in turns:
        check(f"{t['phase']} turn leaves the story's marks and harbour clock alone",t['marks']==t['marksafter'] and t['harbour']==t['harbourafter'],
              f"marks {t['marks']}->{t['marksafter']} harbour {t['harbour']}->{t['harbourafter']}")
    check('no checkpoint written during the day',done['saves']==0 and all(t['saves']==0 for t in turns),f"{done['saves']}")
    errors=[l[:240] for l in text.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error',l) and 'httpserver' not in l]
    check('no engine errors',not errors,'; '.join(errors[:2]))
    summary=dict(builtSha=begin['sha'],seconds=done['seconds'],turns=done['turns'],gap=done['gap'],frames=done['frames'],
        unattended=bool(begin['unattended']),stand=dict(x=stand['x'],y=stand['y'],yaw=stand['yaw']),
        marketLines=[dict(phase=e['phase'],line=e['line'],stamp=e['stamp']) for e in day],turnSpans=spans,lags=lags,retires=retires,
        work=sets,cuts=len(works),turnLines=[{k:t[k] for k in ('i','phase','at','marks','marksafter','harbour','harbourafter','saves')} for t in turns])
    return summary,checks
def saves(*folders):
    """Every .sav file under the folders: path -> (bytes, mtime)."""
    out={}
    for d in folders:
        if Path(d).is_dir():
            for p in Path(d).rglob('*.sav'):out[str(p)]=(p.stat().st_size,p.stat().st_mtime_ns)
    return out
def git(*args):
    try:return subprocess.run(['git',*args],cwd=R,capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError):return None
def report(summary,checks):
    for name,ok,detail in checks:print('PASS' if ok else 'FAIL',name,('('+detail+')') if detail else '',flush=True)
    return all(ok for _,ok,_ in checks)
def read(path):
    text=Path(path).read_text(encoding='utf-8',errors='replace')
    events,fails=parse(text)
    summary,checks=judge(text,events,fails,work_table())
    ok=report(summary,checks)
    print(json.dumps(dict(ok=ok,**{k:summary.get(k) for k in ('builtSha','seconds','turns','gap','turnSpans','lags')}),indent=1))
    return ok
def run():
    opt=lambda k,d=None:next((a.split('=',1)[1] for a in sys.argv if a.startswith(f'--{k}=')),d)
    seconds=float(opt('seconds','600'))
    assert seconds>=500.,'hold at least 500 s'
    gap=float(opt('gap','10'))
    edition=opt('windows')
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe' if edition else root/'Engine/Binaries/Win64/UnrealEditor.exe'
    module=exe if edition else R/'Binaries/Win64/UnrealEditor-Torrid.dll'
    assert module.is_file(),f'no {module}: build first'
    # Refuse before anything runs when the run could not be bound to this commit: a dirty tree, or files under
    # Source/ or Config/ that git does not track (the gate counts every file there as a game input).
    head=git('rev-parse','HEAD')
    dirty=git('status','--porcelain','--untracked-files=all')
    tracked=run_manifest.game_inputs('HEAD') or {}
    extra=sorted(set(run_manifest.game_on_disk())-set(tracked))
    # git status reads a checkout with core.autocrlf=true as clean, but its LF files then hold CRLF on disk, and run.json
    # lists the game inputs only when every one has its commit's bytes (the gate compares git blob ids).
    differ=[p for p,b in sorted(tracked.items()) if not (R/p).is_file() or run_manifest.blob((R/p).read_bytes())!=b]
    if '--allow-dirty' not in sys.argv:
        assert dirty=='',f'the tree is dirty, so run.json could not bind this run: {dirty.splitlines()[:4]} (commit or stash first, or --allow-dirty)'
        assert not extra,f'files under Source/ or Config/ that git does not track: {extra[:4]}'
        assert not differ,(f'{len(differ)} game inputs differ from their bytes at HEAD ({differ[:3]}), so run.json could not bind this run: '
                           'with core.autocrlf=true, run git config core.autocrlf false, then git rm -r --cached -q Source Config && git reset --hard')
    name='MarketDay'+(edition or '')
    with run_manifest.Run('Tools/market_day.py',keep=[name+'.log',name+'.json']) as m:
        m.bind('packaged' if edition else 'editor')
        with tempfile.TemporaryDirectory(dir=R/'Saved',prefix='MarketDay_') as folder,m.keeping(Path(folder)/'Run.log',name+'.log'):
            dest=Path(folder)
            log=dest/'Run.log'
            cmd=[str(exe)] if edition else [str(exe),str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False']
            # The market clock is wall time, so no fixed timestep: the day turns on the wall clock as in play.
            cmd+=['-AshStairs','-WideCity','-SpindleCheck','-MarketDayTest',f'-MarketDaySeconds={seconds:g}','-GuildAudit','-NoSteam','-NoScreenMessages',
                  '-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-unattended','-AudioMixer','-AudioMixerPlatform=AudioMixerNull',
                  '-NoSplash','-NoLiveCoding','-NoP4','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(dest),
                  '-Abslog='+str(log),'-ExecCmds=t.MaxFPS 30']
            assert not any(a.startswith(('-MarketPhase','-MarketNight')) for a in cmd)
            m.module(module);m.launch(cmd)
            before=saves(R/'Saved/SaveGames',dest)
            started=time.strftime('%Y-%m-%dT%H:%M:%S')
            with subprocess.Popen(cmd,cwd=exe.parent if edition else R,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as play:
                m.own(play.pid)
                try:
                    begun=time.monotonic()
                    limit=900.+seconds  # loading and shaders, then the day itself
                    while play.poll() is None:
                        time.sleep(2)
                        if time.monotonic()-begun>limit:raise TimeoutError(f'no end after {limit:.0f} s')
                finally:
                    if play.poll() is None:play.terminate();play.wait()
            code=play.returncode
            m.inv['exitCode']=code
            after=saves(R/'Saved/SaveGames',dest)
            touched=sorted(p for p in set(before)|set(after) if before.get(p)!=after.get(p))
            text=log.read_text(encoding='utf-8',errors='replace')
            events,fails=parse(text)
            summary,checks=judge(text,events,fails,work_table(),gap)
            checks.append(('no .sav file written or changed',not touched,'; '.join(touched[:2])))
            checks.append(('game exited cleanly',code==0,f'exit code {code}'))
            built=summary.get('builtSha')
            # Stale when the game's inputs (as run_manifest counts them) differ between the built commit and HEAD: a commit of
            # evidence alone on top of the build (an earlier runner's logs, as the plan of one folder per run requires) is
            # the same game. An unknown built commit is stale.
            same=bool(built) and built==head or (bool(built) and run_manifest.game_inputs(built) is not None
                and run_manifest.game_inputs(built)==run_manifest.game_inputs(head))
            stale=not same
            if '--allow-stale' not in sys.argv:checks.append(('the binary was built from HEAD\'s game inputs',not stale,f'built {built} HEAD {head}'))
            # The summary's own fields first, then this run's: summary also carries builtSha, and a repeated keyword
            # argument to dict() is a TypeError (round 10 crashed here after the day itself had passed).
            record={**summary,**dict(run=m.name,edition=edition,seconds=seconds,gapLimit=gap,started=started,exitCode=code,treeSha=head,treeDirty=bool(dirty),
                builtSha=built,shaMatch=not stale,workTable=work_table(),
                module=hashlib.sha256(module.read_bytes()).hexdigest(),log=name+'.log',logSha=hashlib.sha256(log.read_bytes()).hexdigest(),
                checks=[dict(name=n,passed=ok,detail=d) for n,ok,d in checks],passed=all(ok for _,ok,_ in checks))}
            out=dest/'Result.json'
            with open(out,'w',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,indent=1)+'\n')
            m.keep(out,name+'.json')
            ok=report(summary,checks)
            if not ok:m.inv.update(status='failed',error='checks failed: '+', '.join(n for n,o,_ in checks if not o)[:500])
    print(json.dumps(dict(run=m.name,passed=ok,**{k:summary.get(k) for k in ('builtSha','seconds','turns','gap','turnSpans','lags')})),flush=True)
    assert ok,'market day checks failed'
if __name__=='__main__':
    path=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--read=')),None)
    if path:sys.exit(0 if read(path) else 1)
    run()
