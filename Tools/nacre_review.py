"""Build the Nacre evidence page from fixed-input editor and Windows captures."""
import subprocess,json,sys
from pathlib import Path
from PIL import Image,ImageStat
import numpy as np
import studio
from velum_capture import check_hand_pixels,digest,windows_control
from movies import executable
R=studio.R
D=studio.S/'Nacre'
B=studio.S/'frames/Blender'
P=R/'Docs/Nacre'
P.mkdir(exist_ok=True)
def load(path):return json.loads(path.read_bytes())
def store(path,data):path.write_bytes((json.dumps(data,indent=2)+'\n').encode())

def inspect():
    for reference in ('Studio','Palm','Detail','Open'):
        with Image.open(R/f'Art/References/HandR/{reference}.png') as im:
            im.convert('RGB').save(P/f'HandR{reference}.webp',lossless=True)
    geo={tag:load(R/'Saved/ImportReview'/(tag+'.json')) for tag in ['Ember','Nacre','Static','ReturnPixels']}
    for k in ('Ember','Nacre','Static'):
        t=geo[k]
        assert t['reversed_faces']==0 and t['uv0_texels']['max']==0 and t['position_mm']['max']<.001
    spread={}
    for k in ('Source','Ember','Nacre'):
        spread[k]=[item['normal_spread'] for item in load(D/(k+'.json'))]
        for name in ('','Back','Palm'):
            Image.open(B/f'Nacre{k}{name}.png').convert('RGB').save(P/(k+name+'.webp'),lossless=True)
    assert np.max(np.abs(np.array(spread['Source'])-spread['Nacre']))<.00001
    Image.open(B/'NacreReturned.png').convert('RGB').save(P/'Returned.webp',lossless=True)
    for i in (51,126):
        Image.open(B/f'VelumTurnNacre{i}.png').convert('RGB').save(P/f'Pose{i}.webp',quality=97)
    sweep=load(studio.S/'Rill/NacreFull.json')
    assert not any(x for a in sweep.values() for x in a.values()) and sum(map(len,sweep.values()))==632
    store(P/'Transfer.json',dict(geometry=geo,spread=spread,poses={name:len(data) for name,data in sweep.items()}))

def stats(path):
    return np.array(Image.open(path).convert('RGB'),float)
def colors():
    reference={}
    for label in ['Detail','Studio','Open','Palm']:
        a=stats(R/f'Art/References/HandR/{label}.png')
        reference[label]=a[a[:,:,0]>90].mean(0).round(2).tolist()
    takes={}
    for tag in ('BrineControl','BrineReady','BrineTint'):
        patch={}
        for i,box in [(126,(.371,.47,.454,.615)),(96,(.389,.506,.474,.61))]:
            with Image.open(D/tag/f'Saved/Screenshots/Rigger{i:04d}.png') as im:
                check_hand_pixels(i,im)
                rect=tuple(round(x*im.size[j%2]) for j,x in enumerate(box))
                patch[i]=[round(x,2) for x in ImageStat.Stat(im.crop(rect).convert('RGB')).mean]
        takes[tag]=patch
    store(P/'Light.json',dict(reference=reference,editor_patches=takes))
    print(reference,takes,flush=True)

def film():
    proof={}
    for name in ('Brine','Marl'):
        new=D/(name+'Windows')
        control=windows_control(name)
        a,b=[load(p/'Result.json') for p in [control,new]]
        assert all(a[x]==b[x] for x in ['size','mask','samples','poses'])
        assert b['log']==digest(new/'Run.log')
        assert len(b['frames'])==len(a['frames'])==480 and len(b['poses'])==80
        assert 'Nacre paired bind 51 / M_Nacre' in b['models']
        proof[name]=dict(build=b['module'],control=a['module'],size=b['size'],frames=len(b['frames']),samples=len(b['samples']),
                         fit_samples=len(b['poses']),actions=b['mask'],maps=[x for x in b['maps'] if '4096x4096' in x])
        assert len(proof[name]['maps'])==27
        for tag,folder,take in [('Before',control,a),('After',new,b)]:
            for i in [96,126,170,464]:
                src=folder/f'Saved/Screenshots/Rigger{i:04d}.png'
                assert digest(src)==take['frames'][i]
                with Image.open(src) as im:
                    if i in (96,126):check_hand_pixels(i,im)
                    im.convert('RGB').save(P/f'{name}{tag}{i}.webp',quality=98,method=5)
        studio.event('Review',name+' / Nacre','Same route and camera in two Windows packages. Inspect the nail rims, veins and wrist.',P/f'{name}After126.webp','Review',P/f'{name}Before126.webp')
        if name=='Brine':
            path=P/'Inspection.mp4'
            subprocess.run([str(executable()),'-v','error','-y','-framerate','24','-start_number','74','-i',str(new/'Saved/Screenshots/Rigger%04d.png'),'-frames:v','148','-an','-threads','3','-c:v','libx264','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',str(path)],check=True)
            studio.event('Export','Nacre / in motion','Inspection and handling in the packaged game at 1080p.',path,'Review')
    store(P/'Game.json',proof)

if __name__=='__main__':
    if '--game-only' not in sys.argv:
        inspect()
        colors()
    if '--windows' in sys.argv or '--game-only' in sys.argv:film()
