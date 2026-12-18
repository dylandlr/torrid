"""Run the ice porter's scripted block test (PorterBlock.inl) and keep its log and per-point record.

python -B Tools/porter_block.py <Run> [--points=LIST] [--from=N] [--count=M] [--timeout=S] [--stuck=S] [--windows=<Edition>] [--read]
LIST is the game's own: comma separated X:Y (pitch-local metres on the Moth pitch), Known (the gate's
counterexamples, the default), Grid (0.25 m over the walk band) or Grid:X0:X1:Y0:Y1:Step.
Writes Docs/Spindle/Logs/<Run>/PorterBlock<Shard>.log and PorterBlock<Shard>.json, where <Shard> is empty for a whole
list and -<from>-<to> for a piece of one. --read parses an existing log again without running the game.
A point passes through the player when her overlap count is above 0, her centre comes within 0.45 m, or the cart or
the ice she carries within the player's 0.22 m padding; it traps them when a side of the exit window was reachable at
the start of the morning and none is with the cart where it ended. Points she never finished (stuck, timeout,
unseated) are listed apart: a still player in her way holds her for good, so for those only the part she walked is tested.
"""
import os,sys,re,time,json,hashlib,shutil,subprocess,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
BODY,PAD=.45,.22
FLOAT=r'-?\d+\.\d+'
NUM=FLOAT+r'|none'
# Each line kind and its keys, in the order the game writes them, with the value each must match.
KINDS={
    'begin':[('sha',r'[0-9a-f]{40}(?:\+dirty|\+unread)?|unknown'),('points',r'\d+'),('from',r'\d+'),('to',r'\d+'),('timeout',FLOAT),('stuck',FLOAT),('phase',r'Morning')],
    'place':[('i',r'\d+'),('x',FLOAT),('y',FLOAT),('wx',FLOAT),('wy',FLOAT),('stand',r'[01]')],
    'point':[('i',r'\d+'),('x',FLOAT),('y',FLOAT),('stand',r'[01]'),('seated',r'[01]'),('stage',r'-1|[0-6]'),('waits',r'\d+'),('held',r'\d+\.\d'),
             ('left',r'[01]'),('parked',r'[01]'),('end',r'left|stuck|unseated|timeout|unwalkable'),('body',NUM),('cart',NUM),('ice',NUM),
             ('overlaps',r'\d+|none'),('residents',r'\d+'),('secs',r'\d+\.\d')],
    'exit':[('i',r'\d+'),('side',r'[WESN]'),('path',r'\d+\.\d\d'),('miss',r'\d+\.\d{3}'),('arrived',r'[01]')],
    'trap':[('i',r'\d+'),('parked',r'[01]'),('before',r'\d+'),('after',r'\d+'),('arrived',r'\d'),('trapped',r'[01]')],
    'complete':[('points',r'\d+'),('overlaps',r'\d+'),('trapped',r'\d+')],
}
LINE=re.compile(r'^(?:\[[^\]\n]*\])*[ \t]*(?:Log\w+:[ \t]*(?:\w+:[ \t]*)?)?PORTERBLOCK (\w+) ?(.*?)[ \t]*\r?$')
LEAVE=re.compile(r'^(?:\[[^\]\n]*\])*[ \t]*(?:Log\w+:[ \t]*(?:\w+:[ \t]*)?)?MOTH porter waits (\d+) held ([\d.]+) s overlaps (\d+) residents (\d+)[ \t]*\r?$')
def value(v):
    if v=='none':return None
    if re.fullmatch(r'-?\d+',v):return int(v)
    if re.fullmatch(FLOAT,v):return float(v)
    return v
def parse(text):
    """Every PORTERBLOCK line, strictly: a line naming PORTERBLOCK that is not one of the kinds above, with exactly its
    keys in order, is an error. Returns (records in order, failures, leave lines by the point they fell in)."""
    out,fails,leaves,at=[],[],{},None
    for n,line in enumerate(text.splitlines(),1):
        if 'PORTERBLOCK' not in line:
            m=LEAVE.match(line)
            if m and at is not None:leaves.setdefault(at,[]).append(dict(waits=int(m[1]),held=float(m[2]),overlaps=int(m[3]),residents=int(m[4])))
            continue
        m=LINE.match(line)
        assert m,f'line {n}: unreadable PORTERBLOCK line: {line[:200]}'
        kind,rest=m[1],m[2]
        if kind=='fail':fails.append(rest);continue
        assert kind in KINDS,f'line {n}: unknown kind {kind}'
        keys=KINDS[kind]
        pat=' '.join(f'{k}=({v})' for k,v in keys)
        g=re.fullmatch(pat,rest)
        assert g,f'line {n}: {kind} does not read as {[k for k,_ in keys]}: {rest[:200]}'
        rec=dict(kind=kind,line=n,**{k:value(g[i+1]) for i,(k,_) in enumerate(keys)})
        if kind=='place':at=rec['i']
        out.append(rec)
    return out,fails,leaves
def judge(records,fails,leaves):
    """The points, each with its exits, trap and leave lines, checked for order and completeness, and the verdicts."""
    begin=[r for r in records if r['kind']=='begin']
    assert len(begin)==1,'one begin line'
    begin=begin[0]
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
        rows.append(dict(i=q['i'],x=q['x'],y=q['y'],world=[p['place']['wx'],p['place']['wy']],stand=bool(q['stand']),seated=bool(q['seated']),
            stage=q['stage'],waits=q['waits'],held=q['held'],left=bool(q['left']),parked=bool(q['parked']),end=q['end'],
            body=q['body'],cart=q['cart'],ice=q['ice'],overlaps=q['overlaps'],residents=q['residents'],secs=q['secs'],
            exitsBefore=t['before'],exitsAfter=t['after'],walkedOut=t['arrived'],exits=[dict(side=e['side'],path=e['path'],miss=e['miss'],arrived=bool(e['arrived'])) for e in p['exits']],
            passesThrough=through,trapped=bool(t['trapped']),leaveLines=p['leave']))
    tested=[r for r in rows if r['end']!='unwalkable']
    summary=dict(points=len(rows),complete=complete,failures=fails,
        passThrough=[r['i'] for r in rows if r['passesThrough']],trapped=[r['i'] for r in rows if r['trapped']],
        unfinished={e:[r['i'] for r in rows if r['end']==e] for e in ('stuck','unseated','timeout')},
        unwalkable=[r['i'] for r in rows if r['end']=='unwalkable'],
        held=[r['i'] for r in tested if r['waits']>0],overlapsTotal=sum(r['overlaps'] or 0 for r in rows),
        minBody=min((r['body'] for r in rows if r['body'] is not None),default=None),
        minCart=min((r['cart'] for r in rows if r['cart'] is not None),default=None),
        minIce=min((r['ice'] for r in rows if r['ice'] is not None),default=None))
    if done:assert done[0]['points']==len(rows) and done[0]['trapped']==len(summary['trapped']),(done[0],len(rows))
    return begin,rows,summary
def git(*args):
    try:return subprocess.run(['git',*args],cwd=R,capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError):return None
def run(name):
    assert name.isalnum(),name
    opt=lambda k,d=None:next((a.split('=',1)[1] for a in sys.argv if a.startswith(f'--{k}=')),d)
    edition=opt('windows')
    first,count=opt('from'),opt('count')
    points=opt('points','Known')
    timeout,stuck=float(opt('timeout','240')),float(opt('stuck','30'))
    docs=R/'Docs/Spindle/Logs'/name
    docs.mkdir(parents=True,exist_ok=True)
    shard=f'-{int(first or 0)}-{int(first or 0)+int(count)}' if count else f'-{int(first)}-end' if first else ''
    log=docs/f'PorterBlock{shard}.log'
    head,dirty=git('rev-parse','HEAD'),git('status','--porcelain','--','Source')
    root=Path(os.environ.get('UE_ROOT',r'C:\Program Files\Epic Games\UE_5.9'))
    exe=R/'Builds'/edition/'Windows/Torrid/Binaries/Win64/Torrid.exe' if edition else root/'Engine/Binaries/Win64/UnrealEditor.exe'
    module=exe if edition else R/'Binaries/Win64/UnrealEditor-Torrid.dll'
    started=time.strftime('%Y-%m-%dT%H:%M:%S')
    if '--read' not in sys.argv:
        # A run that writes no log must not leave an older run's log to be read as its own.
        log.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(dir=R/'Saved',prefix=f'PorterBlock{name}_') as folder:
            dest=Path(folder)
            cmd=[str(exe)] if edition else [str(exe),str(R/'Torrid.uproject'),'-game','-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False']
            # Her walk runs on the wall clock, so no fixed timestep: frames come as fast as they render.
            cmd+=['-AshStairs','-WideCity','-SpindleCheck','-PorterBlockTest='+points,'-MarketPhase=Morning','-GuildAudit','-NoSteam','-NoScreenMessages',
                  '-RenderOffscreen','-windowed','-ResX=1280','-ResY=720','-ForceRes','-unattended','-AudioMixer','-AudioMixerPlatform=AudioMixerNull',
                  '-NoSplash','-NoLiveCoding','-NoP4','-NoGamepad','-DisablePlugins=XInputDevice,ModelContextProtocol','-UserDir='+str(dest),
                  '-Abslog='+str(dest/'Run.log'),f'-PorterBlockTimeout={timeout:g}',f'-PorterBlockStuck={stuck:g}']
            if first:cmd+=[f'-PorterBlockFrom={int(first)}']
            if count:cmd+=[f'-PorterBlockCount={int(count)}']
            # A point is at most its timeout plus the rebuild and the exit walks; the list's length is read from the log.
            with subprocess.Popen(cmd,cwd=exe.parent if edition else R,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as play:
                try:
                    begun=time.monotonic()
                    while play.poll() is None:
                        time.sleep(2)
                        text=(dest/'Run.log').read_text(errors='replace') if (dest/'Run.log').exists() else ''
                        m=re.search(r'PORTERBLOCK begin .*? from=(\d+) to=(\d+)',text)
                        limit=600+(int(m[2])-int(m[1]))*(timeout+60) if m else 1800
                        if time.monotonic()-begun>limit:raise TimeoutError(f'{name}: no end after {limit:.0f} s')
                finally:
                    if play.poll() is None:play.terminate();play.wait()
                    # Kept even when the run timed out or the game died, so a failure can be read.
                    if (dest/'Run.log').exists():shutil.copyfile(dest/'Run.log',log)
                code=play.returncode
    else:code=None
    text=log.read_text(errors='replace')
    records,fails,leaves=parse(text)
    begin,rows,summary=judge(records,fails,leaves)
    errors=[l[:240] for l in text.splitlines() if re.search(': Error:|Ensure condition failed|Fatal error',l) and 'httpserver' not in l]
    built=begin['sha']
    record=dict(run=name,shard=shard,points=points,timeout=timeout,stuck=stuck,edition=edition,started=started if code is not None else None,exitCode=code,
        thresholds=dict(body=BODY,cart=PAD,ice=PAD),
        builtSha=built,treeSha=head,treeDirty=bool(dirty) if dirty is not None else None,
        shaMatch=bool(head) and built==head and not dirty,
        module=hashlib.sha256(module.read_bytes()).hexdigest() if module.exists() else None,
        log=log.relative_to(R).as_posix(),logSha=hashlib.sha256(log.read_bytes()).hexdigest(),
        summary=summary,errors=errors,rows=rows)
    out=log.with_suffix('.json')
    tmp=out.with_name('.'+out.name+'.part')
    tmp.write_text(json.dumps(record,indent=1)+'\n',encoding='utf-8')
    os.replace(tmp,out)
    print(json.dumps(dict(run=name,builtSha=built,shaMatch=record['shaMatch'],**{k:summary[k] for k in ('points','complete','passThrough','trapped','unfinished','unwalkable','overlapsTotal','minBody','minCart','minIce')})),flush=True)
    assert summary['complete'],('incomplete run',fails)
if __name__=='__main__':run(sys.argv[1])
