"""Verify matched lobby frames, topology, access and recorded main game against the chosen preview."""
from PIL import Image
import json, numpy as np
import studio,studio_paths
from studio_streets import R,P,D,digest

def check():
    if not __debug__:raise RuntimeError('Assertions required')
    def read(tag,name='Receipt'):return json.loads((D/tag/(name+'.json')).read_text())
    base=read('TowerControl')
    studio_paths.audit('TowerControl')
    assert read('TowerControl','Paths')['rooms']==read('GuildGame','Paths')['rooms']
    for name in ('sites','rooms','walkers'):
        assert base[name]==read('GuildGame')[name]
    tags=['TowerControl','Tower','TowerCut','TowerLive']
    def shot(tag,i):return D/tag/'Saved/Screenshots'/f'Hall{i:02}.png'
    def image(tag,i):
        with Image.open(shot(tag,i)) as im:
            assert im.size==(1600,900)
            return np.asarray(im.convert('RGB'),dtype=np.float32)
    for tag in tags:
        run=read(tag)
        assert all(run[k]==base[k] for k in ('sites','walkers','rooms'))
        assert len(run['shots'])==28
        assert all(digest(shot(tag,i))==s['hash'] for i,s in enumerate(run['shots']))
        if tag!='TowerControl':
            studio_paths.audit(tag)
            assert read(tag,'Paths')['rooms']==read('TowerControl','Paths')['rooms']
            assert 'GetInitialMipData failed for /Game/' not in (D/tag/'Run.log').read_text(errors='replace')
    archive=D/'TowerLive/Baseline'
    for tag in ('TowerCut','TowerLive'):
        assert digest(archive/tag/'UnrealEditor-Torrid.dll')==read(tag)['module']
    assert read('TowerLive')['room_mesh']==read('TowerCut')['room_mesh']
    source={}
    for name in ['Borough.cpp','BoroughRooms.inl','BoroughRoomCraft.inl','BoroughCameraTest.inl','BoroughHotel.inl','BoroughAllotment.inl']:
        f='Source/Torrid/'+name
        assert (archive/'TowerLive'/f).read_text(encoding='utf-8-sig').strip()==(archive/'TowerCut'/f).read_text(encoding='utf-8-sig').strip()
        source[name]=digest(archive/'TowerLive'/f)
    assert source==json.loads((studio.D/'TowersProof.json').read_text())['source']
    parity=[]
    diffs={}
    for i in range(28):
        game=image('TowerLive',i)
        parity.append(float(np.abs(game-image('TowerCut',i)).mean()))
        if 16<=i<24:
            delta=np.abs(game-image('TowerControl',i))
            diffs[i]=int(np.count_nonzero(delta.max(2)>8))
    ghost={}
    for i in (17,18,20,21,22):
        for t in ('GuildGame','TowerGame'):
            assert digest(shot(t,i))==read(t)['shots'][i]['hash']
        delta=np.abs(image('GuildGame',i)-image('TowerGame',i))
        ghost[i]=int(np.count_nonzero(delta.max(2)>8))
    assert sum(ghost.values())>sum(diffs[i] for i in ghost)
    print('Main vs preview',parity)
    print('Interior pixels changed >8',diffs)
    assert max(parity)<4 and max(parity[16:24])<.01
    assert all(n>9000 if i in (16,19,23) else n<100 for i,n in diffs.items())
    def hot(tag):
        roi=image(tag,16)[20:508,470:845]
        return round(100*float((roi.mean(2)>240).mean()),4)
    light={t:hot(t) for t in ('TowerFit','TowerCut','TowerLive')}
    assert light['TowerLive']<.5 and light['TowerLive']<light['TowerFit']/4
    study={}
    for view in ('Counter','Bezel'):
        for v in ('01_Flat','02_Copper'):
            f=studio.S/'frames/Blender'/f'{view}_Aquifer_{v}.png'
            with Image.open(f) as im:im.verify()
            study[f.name]=digest(f)
    assert len(set(study.values()))==4
    result=dict(accepted_runs=tags,images=112,source=source,blender=study,doorways=read('TowerLive','Paths')['doors'],
          preview_mean_abs_delta=parity,changed_pixels_gt8=diffs,glare_percent=light,
          control_pixels_before_camera_reset=ghost,
          glare_definition='Mean RGB above 240 in [470,20,845,508]. TowerFit was rejected and had an editor listener error.',
          interior_triangles=read('TowerLive')['room_mesh'])
    studio.write(studio.D/'TowersProof.json',json.dumps(result,indent=2))
    print('Glare',light)
if __name__=='__main__':check()
