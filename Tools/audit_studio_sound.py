"""Audit installed effects, backed-up original files and music/dialogue preservation."""
from pathlib import Path
import json
import eleven_master as m,studio
from listen_studio import digest
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def run():
    if not __debug__:raise RuntimeError('Enable assertions')
    root=studio.R
    session=read(m.TAKES/'Session.json')
    originals={i['id'] for i in session['takes']}
    assert len(originals)==len(session['takes'])
    assert originals=={p.stem for p in (m.TAKES/'Originals').glob('*.mp3')}
    assert sum(i['credits'] for i in session['takes'])==session['reported_credits']
    report=read(m.REPORT)
    sources={r['id']:r['sha256'] for group in report['sources'].values() for r in group}
    assert set(sources)==originals
    for key,h in sources.items():assert digest(m.TAKES/'Originals'/(key+'.mp3'))==h
    protected=None
    archived={}
    roots=(root,studio.S/'Final/Preview',studio.S/'Opal/Preview')
    for receipt in sorted((m.TAKES/'Releases').glob('*.json')):
        r=read(receipt)
        if protected is None:protected=r['protected']
        assert protected==r['protected']
        for c in r['changes']:
            orig=root/c['backup']
            assert orig.is_relative_to(m.TAKES/'Legacy') and digest(orig)==c['old']
            assert orig.stem in m.NAMES
            if orig.stem in archived:assert archived[orig.stem]==c['old']
            archived[orig.stem]=c['old']
    assert len(protected)==240 and len([n for n in protected if n.startswith(('VO_','Trial'))])==233
    assert len(m.NAMES)==106 and not (set(protected)&m.NAMES)
    feed=(studio.D/'listen.js').read_text()
    heard=json.loads(feed.removeprefix('const cues=').rstrip(';'))
    assert len(heard)==len(archived) and {r['name'] for r in heard}==set(archived)
    for base in roots:
        audio=base/'Content/AudioSource'
        assert {p.stem for p in audio.glob('*.wav')}==set(protected)|(m.NAMES-{'Crick'})
        for n,h in protected.items():assert digest(audio/(n+'.wav'))==h,(base,n)
        for n,h in archived.items():
            cue=report['outputs'][n]
            assert set(cue['takes'])<=originals and cue['takes']
            f=base/'Art/Crick.pcm' if n=='Crick' else audio/(n+'.wav')
            assert digest(f)==cue['sha256']!=h,(base,n)
    pending=sorted(m.NAMES-set(archived))
    proof=dict(verified_stems=sorted(archived),installed=len(archived),pending=pending,
        archives=len(archived),protected_speech=233,protected_music=7,trees=[str(r.relative_to(root)) for r in roots],
        original_recordings=len(originals),reported_credits=session['reported_credits'])
    studio.write(studio.D/'SoundInventory.json',json.dumps(proof,indent=2))
    print('Verified',len(archived),'installed cues and backups,',len(pending),'pending, 240 protected files in each of three trees.')
if __name__=='__main__':run()
