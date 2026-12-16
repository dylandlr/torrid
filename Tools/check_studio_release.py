"""Tie the local ElevenLabs arrangements to recorded source IDs and full Unreal playback receipts."""
import sys,json
import eleven_master as m,studio,listen_studio,audit_studio_sound
from listen_studio import digest
def check():
    if not __debug__:raise RuntimeError('Assertions required')
    listen_studio.main()
    audit_studio_sound.run()
    d=m.TAKES
    session=json.loads((d/'Session.json').read_text())
    plan=json.loads((d/'Plan.json').read_text())
    report=json.loads(m.REPORT.read_text())
    inventory=json.loads((studio.D/'SoundInventory.json').read_text())
    assert inventory['installed']==106 and not inventory['pending'] and report['complete']
    assert not report['failed_groups'] and not report['pending_groups']
    assert set(report['outputs'])==set(inventory['verified_stems'])==m.NAMES
    measured={}
    for f in sorted(studio.D.glob('*Proof.json')):
        proof=json.loads(f.read_text())
        if 'recording' not in proof:continue
        assert proof.get('rate',proof.get('sample_rate'))==48000
        for name,row in proof.get('cues',proof.get('details')).items():
            assert name not in measured
            score=row['correlation']
            score=min(score) if isinstance(score,list) else score
            assert .96<score<=1.000001
            measured[name]=dict(proof=f.name,correlation=score)
    assert set(measured)==m.NAMES
    original={r['id']:r['key'] for r in session['takes']}
    derived=[]
    for node in plan['nodes']:
        key=node['key']
        cues=m.GROUPS[key]
        if key in set(original.values()):
            assert node['status']=='received'
            continue
        assert node['status'] in ('planned','derived_locally')
        for n in cues:
            recipe=report['outputs'][n]
            assert recipe['arrangement'] and len(set(recipe['takes']))>=2
            if n in m.FOLEY['tracks']:
                assert recipe['recipe_sha256']==digest(m.FOLEY_FILE)
                assert recipe['takes']==[m.FOLEY['byId'][row[0]] for row in m.FOLEY['tracks'][n]]
            assert all(t in original for t in recipe['takes'])
            derived.append(n)
        node.update(status='derived_locally',master_outputs=cues)
    assert len(set(derived))==len(derived)
    if '--reconcile' in sys.argv:
        session.update(pending_groups=0,pending_effects=0,blocked='',derived_outputs=sorted(derived),
            session_notes='All cues installed. Locally arranged cues use original ElevenLabs recordings. Retain individual generations and never retry charged jobs.')
        session.pop('last_unstarted',None)
        for name,data in [('Plan',plan),('Session',session)]:
            m.atomic(d/(name+'.json'),(json.dumps(data,indent=1)+'\n').encode())
    assert not session['pending_effects'] and not session['pending_groups'] and sorted(session['derived_outputs'])==sorted(derived)
    result=dict(verified=len(measured),min_correlation=min(v['correlation'] for v in measured.values()),
                recordings=len(original),locally_arranged=sorted(derived),cues=measured)
    studio.write(studio.D/'SoundRelease.json',json.dumps(result,indent=2))
    print(len(original),'takes,',len(derived),'locally arranged cues,',len(measured),'installed and verified.')
if __name__=='__main__':check()
