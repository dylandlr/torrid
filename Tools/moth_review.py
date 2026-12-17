"""Export the Orso Moth counter comparison and audit his texture residency from verified captures."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageChops,ImageStat
import studio
R=studio.R
sys.path.insert(0,str(R/'.agents/skills/unreal-import-fidelity/scripts'))
import residency
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def export():
    assert __debug__
    out=R/'Docs/Spindle'
    out.mkdir(exist_ok=True)
    edition='Westgate' if '--westgate' in sys.argv else 'Spindle'
    series=studio.S/edition
    control,live=[read(series/k/'Result.json') for k in ('MothControl','MothLive')]
    for key in ('stops','size','module','markets','samples'):
        assert control[key]==live[key],key
    assert len(live['stops'])==13 and live['rig'] and not control['rig'] and not control['moth']
    def shot(sub,db,name):
        p=series/sub/'Saved/Screenshots/Pitch12.png'
        assert sha(p)==db['frames']['12']
        with Image.open(p) as im:
            picture=im.convert('RGB')
            picture.save(out/f'{name}.webp',quality=95,method=5)
            return picture
    old=shot('MothControl',control,'MothBefore')
    cur=shot('MothLive',live,'MothAfter')
    delta=sum(ImageStat.Stat(ImageChops.difference(old,cur)).mean)/3
    assert delta>1.,delta
    # The same camera in the other two market phases, when those runs exist.
    phases={}
    for tag,name in (('MothMorning','Morning'),('MothEvening','Evening')):
        result=series/tag/'Result.json'
        if not result.is_file():continue
        turn=read(result)
        assert turn['module']==live['module'] and turn['phase']==name and turn['rig'],tag
        frame=shot(tag,turn,'Moth'+name)
        phases[name]=dict(dressing=turn['dressing'],maps=turn['moth'],stop=turn['stops'][12],
            meanDelta=round(sum(ImageStat.Stat(ImageChops.difference(old,frame)).mean)/3,3))
    # Blender study renders of the same figure, kept beside the game view.
    blender=R/'Saved/Studio/Moth/Blender'
    studies={}
    for name in ('ReturnFace','ReturnServe','ReturnBack','FitWork'):
        p=blender/f'{name}.png'
        if not p.is_file():continue
        with Image.open(p) as im:im.convert('RGB').save(out/f'Moth{name}.webp',quality=92,method=5)
        studies[name]=sha(p)
    # Every observed use must hold its whole chain at the conversation camera.
    observed=live['moth']
    approved=[m.rsplit(' ',1)[0]+' '+m.rsplit(' ',1)[1].split('/')[1]+'/'+m.rsplit(' ',1)[1].split('/')[1] for m in observed]
    report=residency.audit(approved,observed)
    assert report['passed'],report
    record=dict(size=live['size'],module=live['module'],editor='--editor' in sys.argv or live['size']==[1280,720],
        rig=live['rig'],maps=observed,residency=report,meanDelta=round(delta,3),stop=live['stops'][12],studies=studies,
        dressing=live.get('dressing'),vendors=live.get('vendors'),vendorMaps=live.get('vendorMaps'),phases=phases)
    studio.write(out/'Moth.json',json.dumps(record,indent=2)+'\n')
    print(edition,live['rig'],report['uses'],report['fullyResident'],round(delta,3))
if __name__=='__main__':export()
