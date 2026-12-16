"""Read-backs are relative to audio duration and the 60 Hz rig clock."""
import os,hashlib,json,wave,re
from pathlib import Path
R=Path(__file__).resolve().parents[1]
edition=os.environ.get('TORRID_TAKE','Atelier')
assert re.fullmatch('[a-zA-Z][a-zA-Z0-9_]{1,35}',edition)
d=R/'Art/Motion/Editions'/edition
cfg=json.loads((d/'Choreography.json').read_text(encoding='utf-8-sig'))
items=json.loads((d/'Takes.json').read_text())
assert len(items)==len(cfg['actors'])*3+len(cfg['performance'])+2*len(cfg.get('layered',[]))
if (d/'Verified.json').exists():assert json.loads((d/'Verified.json').read_text())==items
for name in cfg.get('layered',[]):
    outfit=json.loads((d/(name+'_Outfit.json')).read_text())
    assert set(outfit)=={'Body','Boots','Breeches','Belt','Jacket','Silk'}
    for item in outfit.values():
        assert hashlib.sha256((d/(item['key']+'.fbx')).read_bytes()).hexdigest()==item['sha256']
    assert len(set(o['sha256'] for o in outfit.values()))==6
    assert outfit['Silk']['slots']==['Cicada']
    print('PASS',name,len(outfit)-1,'garments plus a covered body')
for k,t in items.items():
    assert abs(60*t['seconds']-t['frames'])<.001
    assert t['actor'] in cfg['actors'] and (d/(t['actor']+'_Performance.blend')).exists()
    assert t['hash']==hashlib.sha256((d/('A_EX_'+k+'.fbx')).read_bytes()).hexdigest(),k
    assert all(0<=x<=t['frames'] for x,tag in t['markers'])
    if t['actor'] in cfg.get('profiles',{}):assert (d/('SK_EX_'+t['actor']+'.fbx')).stat().st_size>1_000_000
    if t['kind'] in ('walk','hurry','survey'):
        c=t.get('cycles',1)
        assert t['markers']==[[j*t['frames']//(2*c),'plant_'+('L','R')[j%2]] for j in range(2*c)]
        if 'cycles' in t:
            assert len(t['gait'])==2
            for foot in t['gait']:
                assert foot['plant_drift_mm']<1 and foot['ground_error_mm']<1,(k,foot)
                lo,hi=foot['knee_range_deg']
                assert 4<lo<18 and 38<hi<72 and foot['knee_delta_deg']<9,(k,foot)
                assert foot['wrist_ankle_correlation']<-.72 and foot['heel_lift_cm']>7 and foot['toe_lift_cm']>3,(k,foot)
            clocks={name:(float(dist),int(n)) for name,dist,n in (row.split() for row in (R/'Content/Models'/('Stride_'+edition+'.txt')).read_text().splitlines())}
            assert abs(clocks[k][0]-c*t['stride_cm'])<1e-5 and clocks[k][1]==t['frames']
            print('PASS',k,'stance, knee, counter-swing, speed',round(t['cm_s'],2))
        assert t['contact_cm']<.035 and t['max_error_cm']<.035
        assert abs(t['cm_s']*t['seconds']-c*t['stride_cm'])<.0001
    if t['kind']=='say':
        assert t['audio']==hashlib.sha256((d/(k+'.wav')).read_bytes()).hexdigest()
        f=R/'Content/AudioSource'/('VO_EX_'+edition+'_'+k+'.wav')
        with wave.open(str(f),'rb') as w:
            assert w.getparams()[:3]==(2,2,44100)
            assert abs(w.getnframes()/w.getframerate()-t['seconds'])<1/60
            assert f.stat().st_size==w.getnframes()*4+44
print('PASS',len(items),'takes',len(cfg['performance']),'PCM clocks')
