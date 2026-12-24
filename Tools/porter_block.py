"""Run the ice porter's scripted block test (PorterBlock.inl) and keep its log and per-point record.

python -B Tools/porter_block.py <Run> [--points=LIST] [--from=N] [--count=M] [--timeout=S] [--stuck=S] [--windows=<Edition>] [--allow-dirty] [--read]
LIST is the game's own: comma separated X:Y (pitch-local metres on the Moth pitch), Known (the gate's
counterexamples, the default), Grid (0.25 m over the walk band) or Grid:X0:X1:Y0:Y1:Step.
Writes Docs/Spindle/Logs/<Run>/PorterBlock<Shard>.log and PorterBlock<Shard>.json, where <Shard> is empty for a whole
list and -<from>-<to> for a piece of one, and records both in the folder's run.json (run_manifest.py, bound like
market_day.py's: build, files and outputs, so the gate can bind the folder). Like market_day.py it refuses to run on a
tree run.json could not bind (dirty, untracked files under Source/ or Config/, or game inputs whose bytes differ from
HEAD) unless --allow-dirty. Shards of one list may share a run folder; a folder of another commit is refused.
--read parses an existing log again without running the game; it rewrites the record beside it only when no run.json
lists that record (else it prints the summary and writes nothing).
A point passes through the player when her overlap count is above 0, her centre comes within 0.45 m, or the cart or
the ice she carries within the player's 0.22 m padding; it traps them when a side of the exit window was reachable at
the start of the morning and none is with the cart where it ended. A still player in her way is walked round (her
'MOTH porter stepped round ...' lines, counted as rounds= on the point line) and a taken seat is moved along her haul
('MOTH porter seated ... along her haul'), so every point should end left: live is true when every walkable point did,
and none by giving up her round. From round 11 (format=11 on the begin line) the point line says how she left
(leave=end|off|short|gaveup|none), and each off, short and gaveup must have her own line for it: 'MOTH porter leaves
<M> m off her lane end past <holder> ...', 'MOTH porter leaves short of her lane end by <M> m for <holder> ...' or
'MOTH porter gives up her round for <holder> ... held'. A round given up (after PorterHoldMost seconds held by one still
holder) ends the point left but not live. Points she never finished (stuck, timeout, unseated) are listed apart and make
the run fail its liveness check; for those only the part she walked is tested for passing through.
"""
import os,sys,re,time,json,hashlib,shutil,subprocess,tempfile
from pathlib import Path
import run_manifest
R=Path(__file__).resolve().parents[1]
BODY,PAD=.45,.22
FLOAT=r'-?\d+\.\d+'
NUM=FLOAT+r'|none'
# Each line kind and its keys, in the order the game writes them, with the value each must match.
KINDS={
    'begin':[('sha',r'[0-9a-f]{40}(?:\+dirty|\+unread)?|unknown'),('points',r'\d+'),('from',r'\d+'),('to',r'\d+'),('timeout',FLOAT),('stuck',FLOAT),('phase',r'Morning'),
             ('format',r'11')],
    'place':[('i',r'\d+'),('x',FLOAT),('y',FLOAT),('wx',FLOAT),('wy',FLOAT),('stand',r'[01]')],
    'point':[('i',r'\d+'),('x',FLOAT),('y',FLOAT),('stand',r'[01]'),('seated',r'[01]'),('stage',r'-1|[0-6]'),('waits',r'\d+'),('held',r'\d+\.\d'),
             ('rounds',r'\d+'),('rests',r'\d+'),('leave',r'none|end|off|short|gaveup'),
             ('left',r'[01]'),('parked',r'[01]'),('end',r'left|stuck|unseated|timeout|unwalkable'),('body',NUM),('cart',NUM),('ice',NUM),
             ('overlaps',r'\d+|none'),('residents',r'\d+'),('secs',r'\d+\.\d')],
    'exit':[('i',r'\d+'),('side',r'[WESN]'),('path',r'\d+\.\d\d'),('miss',r'\d+\.\d{3}'),('arrived',r'[01]')],
    'trap':[('i',r'\d+'),('parked',r'[01]'),('before',r'\d+'),('after',r'\d+'),('arrived',r'\d'),('trapped',r'[01]')],
    'complete':[('points',r'\d+'),('overlaps',r'\d+'),('trapped',r'\d+')],
}
# Older formats, still read so the kept logs parse; keys they lack read None. A log's format is its begin line's
# (format=11, round 11 on) or, with none, its point lines' (10 with rounds= and rests=, 8 without), one for the whole
# log: a format=11 log must have round 11 point lines, and one without format= cannot mix round 10 and round 8 lines.
FORMATS={'begin':[('11',KINDS['begin']),('',[k for k in KINDS['begin'] if k[0]!='format'])],
         'point':[('11',KINDS['point']),('10',[k for k in KINDS['point'] if k[0]!='leave']),('8',[k for k in KINDS['point'] if k[0] not in ('leave','rounds','rests')])]}
LINE=re.compile(r'^(?:\[[^\]\n]*\])*[ \t]*(?:Log\w+:[ \t]*(?:\w+:[ \t]*)?)?PORTERBLOCK (\w+) ?(.*?)[ \t]*\r?$')
LEAVE=re.compile(r'^(?:\[[^\]\n]*\])*[ \t]*(?:Log\w+:[ \t]*(?:\w+:[ \t]*)?)?MOTH porter waits (\d+) held ([\d.]+) s overlaps (\d+) residents (\d+)[ \t]*\r?$')
# Her own lines about a way round and a moved seat (Porter.inl), whole lines after the stamps and the category.
MOTH=r'^(?:\[[^\]\n]*\])*[ \t]*(?:Log\w+:[ \t]*(?:\w+:[ \t]*)?)?MOTH porter '
HOLDER=r'(player|vendor \d+|resident \d+ \S+)'
EVENTS={
    'steps':re.compile(MOTH+r'steps round '+HOLDER+r' at stage ([0-6]) by (\d+\.\d\d) m, back at (-?\d+\.\d) s[ \t]*\r?$'),
    'stepped':re.compile(MOTH+r'stepped round '+HOLDER+r' at stage ([0-6]) after (\d+\.\d\d) s[ \t]*\r?$'),
    'noway':re.compile(MOTH+r'finds no way round '+HOLDER+r' at stage ([0-6])[ \t]*\r?$'),
    'rest':re.compile(MOTH+r'sets the ice down for '+HOLDER+r' at stage ([0-6]) after (\d+\.\d\d) s[ \t]*\r?$'),
    'takeup':re.compile(MOTH+r'takes the ice up at stage ([0-6])[ \t]*\r?$'),
    'seat':re.compile(MOTH+r'seated (\d+\.\d\d) m along her haul after (\d+\.\d) s with her seat taken[ \t]*\r?$'),
    # Round 11: how she left when not at her own lane end.
    'off':re.compile(MOTH+r'leaves (\d+\.\d\d) m off her lane end past '+HOLDER+r' at stage ([0-6])[ \t]*\r?$'),
    'short':re.compile(MOTH+r'leaves short of her lane end by (\d+\.\d\d) m for '+HOLDER+r' at stage ([0-6])[ \t]*\r?$'),
    'gaveup':re.compile(MOTH+r'gives up her round for '+HOLDER+r' at stage ([0-6]) after (\d+\.\d\d) s held[ \t]*\r?$'),
}
# The lines of each format's way round and leaving: a log may hold only its own format's.
FORMAT_EVENTS={'8':set(),'10':{'steps','stepped','noway','rest','takeup','seat'}}
FORMAT_EVENTS['11']=FORMAT_EVENTS['10']|{'off','short','gaveup'}
def value(v):
    if v=='none':return None
    if re.fullmatch(r'-?\d+',v):return int(v)
    if re.fullmatch(FLOAT,v):return float(v)
    return v
def parse(text):
    """Every PORTERBLOCK line, strictly: a line naming PORTERBLOCK that is not one of the kinds above, with exactly its
    keys in order, is an error. Returns (records in order, failures, leave lines by the point they fell in, her way-round
    and seat lines (EVENTS) by the point they fell in)."""
    out,fails,leaves,events,at=[],[],{},{},None
    for n,line in enumerate(text.splitlines(),1):
        if 'PORTERBLOCK' not in line:
            m=LEAVE.match(line)
            if m and at is not None:leaves.setdefault(at,[]).append(dict(waits=int(m[1]),held=float(m[2]),overlaps=int(m[3]),residents=int(m[4])))
            for kind,pattern in EVENTS.items():
                m=pattern.match(line)
                if m and at is not None:events.setdefault(at,[]).append(dict(kind=kind,line=n,fields=list(m.groups())))
            continue
        m=LINE.match(line)
        assert m,f'line {n}: unreadable PORTERBLOCK line: {line[:200]}'
        kind,rest=m[1],m[2]
        if kind=='fail':fails.append(rest);continue
        assert kind in KINDS,f'line {n}: unknown kind {kind}'
        g=None
        for form,keys in FORMATS.get(kind,[('',KINDS[kind])]):
            g=re.fullmatch(' '.join(f'{k}=({v})' for k,v in keys),rest)
            if g:break
        assert g,f'line {n}: {kind} does not read as {[k for k,_ in KINDS[kind]]}: {rest[:200]}'
        rec=dict(kind=kind,line=n)
        rec.update({k:None for k,_ in KINDS[kind]})
        # leave= is a word, and its none is a value of its own, not a distance never sampled.
        rec.update({k:g[i+1] if k=='leave' else value(g[i+1]) for i,(k,_) in enumerate(keys)})
        if kind=='point':rec['format']=form
        if kind=='place':at=rec['i']
        out.append(rec)
    return out,fails,leaves,events
def judge(records,fails,leaves,events=None):
    """The points, each with its exits, trap, leave and way-round lines, checked for order and completeness, and the
    verdicts. The log's format (FORMATS) holds for every point line and its event lines. A point line with rounds=
    (round 10 on) must have exactly that many 'stepped round' lines and rests= that many 'sets the ice down' lines; one
    with leave= (round 11) exactly one line for an off, short or gaveup leave and none for the others. Every walkable
    point should end left, and none by giving up her round (live)."""
    events=events or {}
    begin=[r for r in records if r['kind']=='begin']
    assert len(begin)==1,'one begin line'
    begin=begin[0]
    forms={r['format'] for r in records if r['kind']=='point'}
    if begin['format']==11:assert forms<={'11'},('a format=11 log with older point lines',sorted(forms))
    else:assert len(forms)<=1 and '11' not in forms,('point lines of more than one format, or round 11 lines without format=11',sorted(forms))
    form='11' if begin['format']==11 else (forms.pop() if forms else '10')
    stray=sorted({e['kind'] for mine in events.values() for e in mine}-FORMAT_EVENTS[form])
    assert not stray,(f'lines a format {form} log cannot have',stray)
    points,current=[],None
    for r in records:
        k=r['kind']
        if k=='place':
            assert current is None or current.get('trap'),f'line {r["line"]}: place before the last point ended'
            current=dict(place=r,exits=[],leave=leaves.get(r['i'],[]));points.append(current)
        elif k in ('point','exit','trap'):
            assert current and r['i']==current['place']['i'],f'line {r["line"]}: {k} for a point not placed'
            if k=='point':assert 'point' not in current;current['point']=r
            elif k=='exit':assert 'point' in current and 'trap' not in current;current['exits'].append(r)
            else:assert 'point' in current and 'trap' not in current;current['trap']=r
    done=[r for r in records if r['kind']=='complete']
    want=list(range(begin['from'],begin['to']))
    got=[p['place']['i'] for p in points]
    complete=not fails and len(done)==1 and got==want and all('point' in p and 'trap' in p for p in points)
    rows=[]
    for p in points:
        if 'point' not in p or 'trap' not in p:continue
        q,t=p['point'],p['trap']
        assert (q['x'],q['y'])==(p['place']['x'],p['place']['y'])
        assert len(p['exits'])==bin(t['after']).count('1') and sum(e['arrived'] for e in p['exits'])==t['arrived']
        assert t['trapped']==int(t['before']!=0 and t['after']==0)
        near=lambda v,lim:v is not None and v<lim
        through=[w for w,bad in (('overlaps',(q['overlaps'] or 0)>0),('body',near(q['body'],BODY)),('cart',near(q['cart'],PAD)),('ice',near(q['ice'],PAD))) if bad]
        # Her own leave line, when she left, must agree with the point's count.
        if q['left']:
            assert len(p['leave'])==1 and p['leave'][0]['overlaps']==q['overlaps'],(q['i'],p['leave'])
        mine=events.get(q['i'],[])
        kinds=lambda k:[e for e in mine if e['kind']==k]
        stepped=[dict(holder=e['fields'][0],stage=int(e['fields'][1]),seconds=float(e['fields'][2])) for e in kinds('stepped')]
        rested=[dict(holder=e['fields'][0],stage=int(e['fields'][1]),seconds=float(e['fields'][2])) for e in kinds('rest')]
        seat=[dict(along=float(e['fields'][0]),seconds=float(e['fields'][1])) for e in kinds('seat')]
        if q['rounds'] is not None:
            assert len(stepped)==(q['rounds'] if q['seated'] else 0),(q['i'],'rounds',q['rounds'],len(stepped))
            assert len(rested)==(q['rests'] if q['seated'] else 0),(q['i'],'rests',q['rests'],len(rested))
        if q['leave'] is not None:
            assert (q['leave']=='none')==(not q['left']),(q['i'],'leave',q['leave'],'left',q['left'])
            for how in ('off','short','gaveup'):
                assert len(kinds(how))==int(q['leave']==how),(q['i'],'leave',q['leave'],how,len(kinds(how)))
        assert len(seat)<=1,(q['i'],seat)
        rows.append(dict(i=q['i'],x=q['x'],y=q['y'],world=[p['place']['wx'],p['place']['wy']],stand=bool(q['stand']),seated=bool(q['seated']),
            stage=q['stage'],waits=q['waits'],held=q['held'],left=bool(q['left']),parked=bool(q['parked']),end=q['end'],
            body=q['body'],cart=q['cart'],ice=q['ice'],overlaps=q['overlaps'],residents=q['residents'],secs=q['secs'],
            exitsBefore=t['before'],exitsAfter=t['after'],walkedOut=t['arrived'],exits=[dict(side=e['side'],path=e['path'],miss=e['miss'],arrived=bool(e['arrived'])) for e in p['exits']],
            rounds=q['rounds'],rests=q['rests'],leave=q['leave'],steppedRound=stepped,plannedRounds=len(kinds('steps')),noWayRound=len(kinds('noway')),rested=rested,
            seatedAlong=seat[0]['along'] if seat else None,
            passesThrough=through,trapped=bool(t['trapped']),leaveLines=p['leave']))
    tested=[r for r in rows if r['end']!='unwalkable']
    summary=dict(points=len(rows),complete=complete,failures=fails,
        passThrough=[r['i'] for r in rows if r['passesThrough']],trapped=[r['i'] for r in rows if r['trapped']],
        unfinished={e:[r['i'] for r in rows if r['end']==e] for e in ('stuck','unseated','timeout')},
        unwalkable=[r['i'] for r in rows if r['end']=='unwalkable'],
        held=[r['i'] for r in tested if r['waits']>0],overlapsTotal=sum(r['overlaps'] or 0 for r in rows),
        minBody=min((r['body'] for r in rows if r['body'] is not None),default=None),
        minCart=min((r['cart'] for r in rows if r['cart'] is not None),default=None),
        minIce=min((r['ice'] for r in rows if r['ice'] is not None),default=None),
        steppedRound=[r['i'] for r in rows if r['steppedRound']],rested=[r['i'] for r in rows if r['rested']],
        seatedAlong=[r['i'] for r in rows if r['seatedAlong'] is not None],
        format=form,leftOff=[r['i'] for r in rows if r['leave']=='off'],leftShort=[r['i'] for r in rows if r['leave']=='short'],
        gaveUp=[r['i'] for r in rows if r['leave']=='gaveup'],heldMost=max((r['held'] for r in tested),default=None),
        live=bool(tested) and all(r['end']=='left' and r['leave']!='gaveup' for r in tested))
    summary['passed']=summary['complete'] and summary['live'] and not summary['passThrough'] and not summary['trapped']
    if done:assert done[0]['points']==len(rows) and done[0]['trapped']==len(summary['trapped']),(done[0],len(rows))
    return begin,rows,summary
def git(*args):
    try:return subprocess.run(['git',*args],cwd=R,capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError):return None
def listed(folder,name):
    """Whether the folder's run.json lists a file of this name among any invocation's kept outputs."""
    p=folder/'run.json'
    if not p.is_file():return False
    record=json.loads(p.read_text(encoding='utf-8'))
    return any(o.get('file')==name for i in record.get('invocations',[]) for o in i.get('outputs',[]))
def bindable():
    """Why run.json could not bind a run of this tree (market_day.py's checks), or an empty list."""
    why=[]
    dirty=git('status','--porcelain','--untracked-files=all')
    if dirty:why.append(f'the tree is dirty: {dirty.splitlines()[:4]}')
    tracked=run_manifest.game_inputs('HEAD') or {}
    extra=sorted(set(run_manifest.game_on_disk())-set(tracked))
    if extra:why.append(f'files under Source/ or Config/ that git does not track: {extra[:4]}')
    differ=[p for p,b in sorted(tracked.items()) if not (R/p).is_file() or run_manifest.blob((R/p).read_bytes())!=b]
    if differ:why.append(f'{len(differ)} game inputs differ from their bytes at HEAD ({differ[:3]}); with core.autocrlf=true, run '
                         'git config core.autocrlf false, then git rm -r --cached -q Source Config && git reset --hard')
    return why
def record_of(name,shard,points,timeout,stuck,edition,started,code,head,dirty,module,log,text,logsha):
    records,fails,leaves,events=parse(text)
    begin,rows,summary=judge(records,fails,leaves,events)
    errors=[l[:240] for l in text.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error',l) and 'httpserver' not in l]
    built=begin['sha']
    return dict(run=name,shard=shard,points=points,timeout=timeout,stuck=stuck,edition=edition,started=started,exitCode=code,
        thresholds=dict(body=BODY,cart=PAD,ice=PAD),
        builtSha=built,treeSha=head,treeDirty=bool(dirty) if dirty is not None else None,
        shaMatch=bool(head) and built==head and not dirty,
        module=hashlib.sha256(module.read_bytes()).hexdigest() if module.exists() else None,
        log=log,logSha=logsha,summary=summary,errors=errors,rows=rows)
def report(record):
    summary=record['summary']
    print(json.dumps(dict(run=record['run'],builtSha=record['builtSha'],shaMatch=record['shaMatch'],**{k:summary[k] for k in (
        'points','format','complete','live','passed','passThrough','trapped','unfinished','unwalkable','steppedRound','rested','seatedAlong',
        'leftOff','leftShort','gaveUp','heldMost','overlapsTotal','minBody','minCart','minIce')})),flush=True)
def run(name):
    assert name.isalnum(),name
    opt=lambda k,d=None:next((a.split('=',1)[1] for a in sys.argv if a.startswith(f'--{k}=')),d)
    edition=opt('windows')
    first,count=opt('from'),opt('count')
    points=opt('points','Known')
    timeout,stuck=float(opt('timeout','240')),float(opt('stuck','30'))
    docs=R/'Docs/Spindle/Logs'/name
    shard=f'-{int(first or 0)}-{int(first or 0)+int(count)}' if count else f'-{int(first)}-end' if first else ''
    stem=f'PorterBlock{shard}'
    head,dirty=git('rev-parse','HEAD'),git('status','--porcelain','--','Source')
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe' if edition else root/'Engine/Binaries/Win64/UnrealEditor.exe'
    module=exe if edition else R/'Binaries/Win64/UnrealEditor-Torrid.dll'
    rel=(docs/f'{stem}.log').relative_to(R).as_posix()
    if '--read' in sys.argv:
        log=docs/f'{stem}.log'
        text=log.read_text(errors='replace')
        record=record_of(name,shard,points,timeout,stuck,edition,None,None,head,dirty,module,rel,text,hashlib.sha256(log.read_bytes()).hexdigest())
        out=log.with_suffix('.json')
        if listed(docs,out.name):print(f'{out.relative_to(R).as_posix()} is listed in run.json: not rewritten',flush=True)
        else:
            tmp=out.with_name('.'+out.name+'.part')
            tmp.write_text(json.dumps(record,indent=1)+'\n',encoding='utf-8')
            os.replace(tmp,out)
        report(record)
        assert record['summary']['complete'],('incomplete run',record['summary']['failures'])
        return
    if '--allow-dirty' not in sys.argv:
        why=bindable()
        assert not why,'run.json could not bind this run: '+'; '.join(why)+' (commit or stash first, or --allow-dirty)'
    # run.json in the run folder lists the log and the record this invocation keeps, bound like market_day.py's, so the
    # folder holds no file run.json does not list and another runner (or another shard) can still use it.
    record=None
    with run_manifest.Run('Tools/porter_block.py',keep=[stem+'.log',stem+'.json'],name=name) as m:
        m.bind('packaged' if edition else 'editor')
        with tempfile.TemporaryDirectory(dir=R/'Saved',prefix=f'PorterBlock{name}_') as folder,m.keeping(Path(folder)/'Run.log',stem+'.log'):
            dest=Path(folder)
            log=dest/'Run.log'
            cmd=[str(exe)] if edition else [str(exe),str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False']
            # Her walk runs on the wall clock, so no fixed timestep: frames come as fast as they render.
            cmd+=['-AshStairs','-WideCity','-SpindleCheck','-PorterBlockTest='+points,'-MarketPhase=Morning','-GuildAudit','-NoSteam','-NoScreenMessages',
                  '-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-unattended','-AudioMixer','-AudioMixerPlatform=AudioMixerNull',
                  '-NoSplash','-NoLiveCoding','-NoP4','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(dest),
                  '-Abslog='+str(log),f'-PorterBlockTimeout={timeout:g}',f'-PorterBlockStuck={stuck:g}']
            if first:cmd+=[f'-PorterBlockFrom={int(first)}']
            if count:cmd+=[f'-PorterBlockCount={int(count)}']
            if module.is_file():m.module(module)
            m.launch(cmd)
            started=time.strftime('%Y-%m-%dT%H:%M:%S')
            # A point is at most its timeout plus the rebuild and the exit walks; the list's length is read from the log.
            with subprocess.Popen(cmd,cwd=exe.parent if edition else R,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as play:
                m.own(play.pid)
                try:
                    begun=time.monotonic()
                    while play.poll() is None:
                        time.sleep(2)
                        text=log.read_text(errors='replace') if log.exists() else ''
                        found=re.search(r'PORTERBLOCK begin .*? from=(\d+) to=(\d+)',text)
                        limit=600+(int(found[2])-int(found[1]))*(timeout+60) if found else 1800
                        if time.monotonic()-begun>limit:raise TimeoutError(f'{name}: no end after {limit:.0f} s')
                finally:
                    if play.poll() is None:play.terminate();play.wait()
            code=play.returncode
            m.inv['exitCode']=code
            text=log.read_text(errors='replace')
            record=record_of(name,shard,points,timeout,stuck,edition,started,code,head,dirty,module,rel,text,hashlib.sha256(log.read_bytes()).hexdigest())
            out=dest/'Result.json'
            with open(out,'w',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,indent=1)+'\n')
            m.keep(out,stem+'.json')
            summary=record['summary']
            if not summary['passed']:
                m.inv.update(status='failed',error=('incomplete; ' if not summary['complete'] else '')+'points not left: '+json.dumps(summary['unfinished'])
                             +'; gave up '+json.dumps(summary['gaveUp'])+'; pass through '+json.dumps(summary['passThrough'])+'; trapped '+json.dumps(summary['trapped']))
    report(record)
    assert record['summary']['complete'],('incomplete run',record['summary']['failures'])
    assert record['summary']['passed'],('block test failed',{k:record['summary'][k] for k in ('live','unfinished','gaveUp','passThrough','trapped')})
if __name__=='__main__':run(sys.argv[1])
