"""Check Nine Wells sources, round trips, matched approaches and collision samples."""
from studio_streets import D,P,R,digest
from PIL import Image
import json,sys,re,os,numpy as np
import studio,studio_paths
def read(tag,file):
    return json.loads((D/tag/(file+'.json')).read_text())
def jpg(tag,i):
    return D/('Lathe'+tag)/'Saved/Lathe'/f'Approach{i:03}.jpg'
def hall(tag,i):
    return D/tag/'Saved/Screenshots'/f'Hall{i:02}.png'
def delta(a,b):
    with Image.open(a) as x,Image.open(b) as y:
        return round(float(np.abs(np.asarray(x.convert('RGB'),dtype=float)-np.asarray(y.convert('RGB'),dtype=float)).mean()),5)
def check(packaged):
    if not __debug__:raise RuntimeError('enable assertions')
    archive=D/'TowerWells/Baseline'
    src={}
    for n in ['Borough.cpp','BoroughCameraTest.inl','BoroughRoomCraft.inl','BoroughVisit.inl','BoroughAllotment.inl',
              'BoroughHotel.inl','BoroughRooms.inl']:
        f='Source/Torrid/'+n
        assert (archive/'TowerWells'/f).read_text(encoding='utf-8-sig').strip()==(archive/'TowerKiln'/f).read_text(encoding='utf-8-sig').strip()
        src[n]=digest(archive/'TowerWells'/f)
    for n in ['M_NineWells.uasset','T_NineWells.uasset']:
        f='Content/Workshop/Lathe/'+n
        assert digest(P/f)==digest(R/f)
        src[n]=digest(R/f)
    art=R/'Art/Lathe/T_NineWells.png'
    with Image.open(art) as im:assert im.size==(2048,2048)
    src[art.name]=digest(art)
    assert src==json.loads((studio.D/'WellsProof.json').read_text())['assets']
    assert 'NINE_WELLS_OK' in (R/'Saved/Logs/KilnCheck.log').read_text(errors='replace')
    baseline=read('TowerLive','Receipt')
    for tag in ['TowerKiln','TowerWells']:
        a=read(tag,'Receipt')
        assert all(a[k]==baseline[k] for k in ('walkers','rooms','sites'))
        assert len(a['shots'])==28
        for i,r in enumerate(a['shots']):assert digest(hall(tag,i))==r['hash']
        assert a['module']==digest(archive/tag/'UnrealEditor-Torrid.dll')
        assert 'VEY ceramic M_NineWells 192 faces' in (D/tag/'Run.log').read_text(errors='replace')
        studio_paths.audit(tag)
        assert read(tag,'Paths')['rooms']==read('TowerLive','Paths')['rooms']
    views=[delta(hall('TowerKiln',i),hall('TowerWells',i)) for i in range(28)]
    print('Max mean RGB difference exterior / interior',max(views),max(views[16:24]))
    assert max(views)<4 and max(views[16:24])<.02
    rooms=read('TowerWells','Receipt')['room_mesh']
    assert rooms==read('TowerKiln','Receipt')['room_mesh'] and rooms[1:]==baseline['room_mesh'][1:]
    assert 0<int(rooms[0][1])-int(baseline['room_mesh'][0][1])<11000
    results={}
    for tag in ['Original','Turn','Bead','Kiln','Main','Repeat','PreviewRepeat']+(['Windows','Shown','Loaded','Close','Ready'] if packaged else []):
        loc='Lathe'+tag
        data=read(loc,'Proof')
        assert len(data['frames'])==len(data['poses'])==72 and data['poses']==read('LatheOriginal','Proof')['poses']
        assert digest(D/loc/'Run.log')==data['run']
        assert digest(D/loc/'Approach.mp4')==data['movie']
        for i,v in enumerate(data['frames']):assert digest(jpg(tag,i))==v
        if tag in ('Kiln','Main','Repeat','PreviewRepeat','Windows','Shown','Loaded','Close','Ready'):
            assert 'VEY ceramic M_NineWells 192 faces' in (D/loc/'Run.log').read_text(errors='replace')
            assert data['geometry']==[rooms[0]]
            if tag not in ('Windows','Shown','Ready'):assert data['module']==read('TowerKiln' if tag in ('Kiln','PreviewRepeat') else 'TowerWells','Receipt')['module']
            else:assert data['module']==digest(R/'Builds/NineWells/Windows/Torrid/Binaries/Win64/Torrid.exe')
        ref={'Shown':'Loaded','Ready':'Close'}.get(tag,'Kiln')
        cfg=(D/loc/'Run.log').read_text(errors='replace')
        if tag in ('Shown','Loaded'):assert 'Set CVar [[r.Streaming.FullyLoadUsedTextures:1]]' in cfg
        if tag in ('Close','Ready'):assert 'Set CVar [[r.Streaming.Boost:2.5]]' in cfg and 'Set CVar [[r.Streaming.FramesForFullUpdate:2]]' in cfg
        changes=[delta(jpg(tag,i),jpg(ref,i)) for i in range(72)]
        print(tag,'average and worst frame vs',ref,round(np.mean(changes),4),max(changes))
        results[tag]=dict(reference=ref,hash=data['movie'],mean_error=float(np.mean(changes)),max_error=max(changes))
        if tag=='Main':results[tag]['passed_initial_motion_check']=max(changes)<.25
        if tag in ('Windows','Shown','Ready'):results[tag]['passed_motion_check']=max(changes)<4
    # Keep the initial failure visible alongside the independent repeat.
    replay=[delta(jpg('Repeat',i),jpg('PreviewRepeat',i)) for i in range(72)]
    print('Fresh replay max / mean',max(replay),np.mean(replay))
    assert max(replay)<.25
    if packaged:
        a=read('LatheWindowsRooms','Proof')
        assert a['addresses']==baseline['rooms'] and a['geometry']==rooms
        studio_paths.audit('LatheWindowsRooms')
        assert read('LatheWindowsRooms','Paths')['rooms']==read('TowerLive','Paths')['rooms']
        diffs=[delta(hall('TowerWells',i),hall('LatheWindowsRooms',i)) for i in range(16,24)]
        print('Windows room differences',diffs)
        assert max(diffs)<4
        for i,expected in enumerate(a['frames']):assert digest(hall('LatheWindowsRooms',i+16))==expected
        assert a['module']==read('LatheWindows','Proof')['module']
        assert results['Shown']['passed_motion_check']
        assert results['Ready']['passed_motion_check']
        for n in ('Close','Ready'):
            loc='Lathe'+n+'Rooms'
            config=read(loc,'Proof')
            assert config['addresses']==a['addresses'] and config['geometry']==rooms
            assert config['module']==read('Lathe'+n,'Proof')['module']
            cfg=(D/loc/'Run.log').read_text(errors='replace')
            assert 'Set CVar [[r.Streaming.Boost:2.5]]' in cfg and 'Set CVar [[r.Streaming.FramesForFullUpdate:2]]' in cfg
            for i,expected in enumerate(config['frames']):assert digest(hall(loc,i+16))==expected
        detail=[delta(hall('LatheCloseRooms',i),hall('LatheReadyRooms',i)) for i in range(16,24)]
        print('Detail rooms',detail)
        assert max(detail)<4
    report=dict(detail_rooms=detail if packaged else None,repeat_delta=replay,assets=src,entry_views=views,walks=results,windows_rooms=diffs if packaged else None,doors=read('TowerWells','Paths')['doors'],room_triangles=rooms)
    studio.write(studio.D/('WellsWindows.json' if packaged else 'WellsProof.json'),json.dumps(report,indent=2))
if __name__=='__main__':check('--windows' in sys.argv)
