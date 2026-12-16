"""Compare the selected previews with the compiled game and validate route and source parity."""
from PIL import Image, ImageChops, ImageStat
import json
import studio, studio_paths
from studio_streets import R,P,D,digest
def compare():
    assert __debug__
    def read(tag,file='Receipt'):return json.loads((D/tag/(file+'.json')).read_text())
    tags=['MainGame','Guild','GuildFit','GuildGame']
    base,a,b,game=(read(t) for t in tags)
    assert b['sites']==game['sites']==a['sites']
    for tag in tags:
        rec=read(tag)
        assert rec['rooms']==base['rooms'] and rec['walkers']==base['walkers']
        assert [r[:-1] for r in rec['sites']]==[r[:-1] for r in base['sites']]
        assert read(tag,'Materials')==read('MainGame','Materials')
        assert len(rec['shots'])==28
        for i,row in enumerate(rec['shots']):
            assert row['name']==f'Hall{i:02d}.png' and row['id']==i
            assert row['hash']==digest(D/tag/'Saved/Screenshots'/row['name'])
    sources={}
    for n in ['BoroughCameraTest','BoroughRooms','BoroughRoomCraft','BoroughFacades','BoroughStalls','BoroughSunbreak']:
        f='Source/Torrid/'+n+'.inl'
        archive=D/'GuildGame/Baseline'/f
        if not archive.exists():
            assert (P/f).read_text(encoding='utf-8-sig').strip()==(R/f).read_text(encoding='utf-8-sig').strip()
        sources[n]=digest(archive if archive.exists() else R/f)
    assert sources==json.loads((studio.D/'GuildProof.json').read_text())['sources']
    for tag,root in [('GuildFit',P),('GuildGame',R)]:
        assert digest(D/'GuildGame/Baseline'/tag/'UnrealEditor-Torrid.dll')==read(tag)['module']
        studio_paths.audit(tag)
    paths=read('GuildGame','Paths')
    assert paths['rooms']==read('GuildFit','Paths')['rooms']
    deltas=game['triangle_increase']
    pct=[round(100*d/int(row[-1]),3) for d,row in zip(deltas,base['sites'])]
    assert all(0<x<4 for x in pct[:15]) and pct[-1]==0
    def error(path,left,right):
        with Image.open(D/left/path) as a,Image.open(D/right/path) as b:
            diff=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
            return round(sum(ImageStat.Stat(diff).mean)/3,6)
    parity=[];effect=[]
    for row in game['shots']:
        path='Saved/Screenshots/'+row['name']
        parity.append(error(path,'GuildFit','GuildGame'))
        effect.append(error(path,'MainGame','GuildGame'))
    print('Preview to game',parity)
    print('Changes',effect)
    assert max(parity)<4 and all(v>0 for v in effect[16:24])
    frames={}
    for angle in ('Rail','Pier'):
        for variant in ('01_Control','02_Worn'):
            f=studio.S/'frames/Blender'/f'{angle}_BrassShoe_{variant}.png'
            with Image.open(f) as im:im.verify()
            frames[f.name]=digest(f)
    assert len(set(frames.values()))==4
    report=dict(passes=tags,blender=frames,sources=sources,main_module=game['module'],
        screenshots=112,new_captures=84,percent_triangle_increase=pct,
        preview_to_game_mean_abs_rgb=parity,original_to_game_mean_abs_rgb=effect,paths=paths)
    studio.write(studio.D/'GuildProof.json',json.dumps(report,indent=2))
    print('Verified',paths['doors'],'doors and 112 images. Maximum triangle increase',max(pct))
if __name__=='__main__':compare()
