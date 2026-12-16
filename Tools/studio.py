"""Torrid local production monitor. No listener, network calls or desktop capture."""
from pathlib import Path
import os,json,sys,time,datetime as dt,uuid,subprocess
from PIL import Image
R=Path(__file__).resolve().parents[1]
D=R/'Previews/Studio'
S=R/'Saved/Studio'
def now():return dt.datetime.now().astimezone().isoformat(timespec='seconds')
def init():
    for p in [D,S/'events',S/'frames/Unreal',S/'frames/Blender',S/'exports',S/'sound',S/'jobs']:p.mkdir(parents=True,exist_ok=True)
def write(p,s):
    tmp=p.with_name('.'+uuid.uuid4().hex+'.part')
    tmp.write_text(s,encoding='utf-8')
    for n in range(8):
        try:os.replace(tmp,p);return
        except PermissionError:time.sleep(.07)
    raise RuntimeError(p)
def rel(p):
    p=Path(p).resolve()
    if not p.is_relative_to(R) or p.suffix.lower() not in ('.png','.jpg','.webp','.mp4','.wav','.blend','.fbx','.glb','.json','.html'):raise ValueError(p)
    return '../../'+p.relative_to(R).as_posix()
def event(kind,title,note,media=None,decision='',prior=None):
    init()
    data=dict(kind=kind,title=title,note=note,decision=decision,at=now(),id=str(time.time_ns()))
    if media:
        p=Path(media).resolve()
        assert p.is_file()
        data.update(file=rel(p),bytes=p.stat().st_size)
    if prior:data.update(before=rel(prior))
    write(S/'events'/(data['id']+'.json'),json.dumps(data))
def job(key,label,detail,state='running',done=0,total=0):
    assert key in ('Blender','Unreal','Audio','Review') and state in ('running','waiting','done','failed','idle')
    init();write(S/'jobs'/(key+'.json'),json.dumps(dict(title=label,note=detail,state=state,done=done,total=total,at=now())))
def snapshot():
    events=[]
    for p in sorted((S/'events').glob('*.json'),reverse=True):
        events.append(json.loads(p.read_text(encoding='utf-8-sig')))
    jobs={p.stem:json.loads(p.read_text(encoding='utf-8-sig')) for p in (S/'jobs').glob('*.json')}
    return dict(events=events,jobs=jobs,ts=int(time.time()*1000))
def publish():
    write(D/'feed.js','window.renderDesk('+json.dumps(snapshot(),ensure_ascii=True)+');')
def follow():
    init()
    import msvcrt
    with open(S/'watch.lock','a+b') as lock:
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:print('Monitor already active');return
        started=time.time();scanned={};prev={};last=None;beat=-10
        while not ((S/'stop').exists() and (S/'stop').stat().st_mtime>=started):
            # Auto-ingest only complete, stable preview files. No source assets are changed.
            changed={}
            for p in (S/'frames').glob('*/*.png'):
                if p.parent.name not in ['Blender','Unreal']:continue
                try:
                    z=p.stat(); key=str(p); sig=(z.st_size,z.st_mtime_ns);changed[key]=sig
                    if prev.get(key)!=sig or scanned.get(key)==sig:continue
                    marker=S/'events'/(str(z.st_mtime_ns)+'.json')
                    if marker.exists():scanned[key]=sig;continue
                    with Image.open(p) as im:im.verify()
                    data=dict(kind=p.parent.name,title=p.stem.replace('_',' '),note='New render available for review.',at=dt.datetime.fromtimestamp(z.st_mtime).astimezone().isoformat(timespec='seconds'),file=rel(p),bytes=z.st_size,decision='',id=str(z.st_mtime_ns))
                    write(marker,json.dumps(data));scanned[key]=sig
                except (OSError,SyntaxError,ValueError):continue
            prev=changed
            # Keep an idle room inexpensive. Rewrite the archive only after a change.
            try:
                sig=tuple((f.name,f.stat().st_mtime_ns) for folder in ('jobs','events') for f in sorted((S/folder).glob('*.json')))
                if sig!=last:
                    publish();last=sig
            except (PermissionError,FileNotFoundError):
                # Windows can briefly lock a status file during atomic replacement.
                # Keep the last complete feed and retry the snapshot next tick.
                last=None
            if time.monotonic()-beat>=3:
                write(D/'heartbeat.js','window.studioPulse('+str(int(time.time()*1000))+');')
                beat=time.monotonic()
            time.sleep(1)
        print('Stopped')
if __name__=='__main__':
    init()
    if sys.argv[1]=='watch':follow()
    elif sys.argv[1]=='stop':(S/'stop').touch()
    elif sys.argv[1]=='init':
        if not list((S/'events').glob('*.json')):
            event('Blender','Brine  /  crown study','Earlier Blender render. Narrower silver streaks and swept hair.','Saved/Ochre/Crown/BrineFrontAfter.png','Baseline','Saved/Ochre/Crown/BrineFrontBefore.png')
            event('Unreal','Brine  /  Ash Row','Earlier 4K game capture. The eye socket falls into deep shadow under the brow.','Previews/Ochre/Fitting/Brine/FitQuiet.png','Baseline','Previews/Ochre/Fitting/Brine/OriginalQuiet.png')
            event('Review','Starting point','Compare the same cameras, poses and light. Inspect eyes, skin, braids and fabric in the street. Keep the original assets and the 38 expression controls intact.')
            job('Blender','Surface study','Preparing a matched portrait','waiting')
            job('Unreal','Ash Row','Original 4K view retained','waiting')
            job('Audio','ElevenLabs','Checking non-speech cue assignments','running')
            job('Review','First comparison','Originals are available','waiting')
        publish()
    elif sys.argv[1]=='event':event(*sys.argv[2:]);publish()
    elif sys.argv[1]=='job':job(*sys.argv[2:]);publish()
