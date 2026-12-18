"""Integrity gates for both player skeletons before import, after reload and after publication."""
import hashlib,json,os,re
from pathlib import Path
R=Path(__file__).resolve().parents[1]
name=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',name)
D=R/'Art/Player'/name
def load(k):return json.loads((D/(k+'.json')).read_text(encoding='utf-8-sig'))
cfg=load('Cut');body=load('Body');camera=load('Hands')
items={**body['assets'],**camera}
v2=body.get("schema")==2
if v2:
    assert body['anatomy']==cfg['anatomy']
    face_slot='Head' if (D/'Head.glb').is_file() else 'VeyFace'
    assert items['SK_Rigger_Face']['slots']==[face_slot]
    assert face_slot in items['SK_Rigger_Base']['slots']
    assert {'VeyFace','Twill'}.issubset(items['SK_Rigger_Base']['slots'])
    for key in ('Coat','Belt'):
        assert 'Ochre' in items['SK_Rigger_'+key]['slots']
    for key in ('Stand','Walk','Sprint','BodyExamine','BodyReach'):
        anim=items['A_Rigger_'+key]
        if key.startswith('Body'):assert anim['frames']==items['A_Rigger_'+key[4:].lower()]['frames']
        cloth=anim['cloth']
        assert cloth['solver']=='Verlet_PBD' and cloth['substeps']>=3 and cloth['particles_per_panel']>=20
        for side in ('_L','_R'):
            assert cloth[side]['maximum_proxy_overlap_cm']<.9
            if key in ('Walk','Sprint'):assert cloth[side]['excursion_deg']>3
assert len(items)==(24 if v2 else 20) and len(body['bones'])==len(set(body['bones']))==64
for s in ('_L','_R'):
    for joint in ('thigh','shin','foot','toe','patella','flap','hand','digit4_2','digit0_2'):
        assert joint+s in body['bones']
for k,v in items.items():
    assert hashlib.sha256((D/(k+'.fbx')).read_bytes()).hexdigest()==v['sha'],k
    if k.startswith('SK_'):
        # A masked cut keeps its hood on, so its separate head mesh is only the neck stub.
        assert v['vertices']>(60 if k=='SK_Rigger_Face' and cfg.get('masked') else 1000) and len(v['slots'])>0
    else:
        assert 28<=v['frames']<=300
        if k in camera:assert v['max_delta_cm']<7
        else:assert v['contact_cm']<.25
for leg,arm in [('Walk','stride'),('Sprint','dash'),('Stand','rest')]:
    foot=items['A_Rigger_'+leg]
    assert foot['frames']==items['A_Rigger_'+arm]['frames']
    assert foot['stride_cm']==cfg['stride_cm'][leg]
    assert bool(foot['flight_frames'])==(leg=='Sprint')
assert not set(camera['SK_Rigger_Cuffs']['slots']).intersection(camera['SK_Rigger_Hands']['slots'])
clock=(R/'Content/Models'/(name+'Stride.txt')).read_text(encoding='utf-8-sig')
assert list(map(float,clock.split()))==[cfg['stride_cm']['Walk'],cfg['stride_cm']['Sprint']]
if (D/'Verified.json').exists():
    for k,h in load('Verified').items():
        assert hashlib.sha256((D/(k+'.fbx' if k in items else k)).read_bytes()).hexdigest()==h,k
    assert not (D/'Pending.json').exists()
    for k in items:assert (R/'Content/Workshop/Player'/name/(k+'.uasset')).is_file()
    print('PASS independently reloaded packages and signatures')
print('PASS',('14 meshes, 10 performances,' if v2 else '12 meshes, 8 performances,'),' 2 synchronized skeletons, sole contact, finger names and run flight')
