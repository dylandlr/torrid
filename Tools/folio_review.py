"""Rebuild the fixed-pose Folio comparison and the unretimed Windows clip."""
import re,json,subprocess
from pathlib import Path
from PIL import Image
import numpy as np
from velum_capture import digest,check_hand_pixels
from movies import executable
import studio

D=studio.S/'Folio'
P=studio.R/'Docs/Folio'
def read(p):return json.loads(p.read_bytes())
def save(file,data):file.write_bytes((json.dumps(data,indent=2,allow_nan=False)+'\n').encode())
def picture(folder,record,i):
    path=folder/f'Saved/Screenshots/Rigger{i:04d}.png'
    frames=record['frames']
    assert frames[str(i) if isinstance(frames,dict) else i]==digest(path)
    im=Image.open(path).convert('RGB')
    if i in (96,126):check_hand_pixels(i,im)
    return im

def check(tag,base):
    a,b=studio.S/'Tessera'/base,D/tag
    if not (a/'Result.json').exists():a=D/(base+'Control')
    ref,now=[read(p/'Result.json') for p in (a,b)]
    assert all(ref[k]==now[k] for k in ('edition','size','poses','mask','samples'))
    assert len(now['poses'])==len(now['samples'])==80
    assert len(now['frames']) in (33,480) and len(ref['frames']) in (33,480)
    assert now['log']==digest(b/'Run.log') and ref['log']==digest(a/'Run.log')
    log=(b/'Run.log').read_text(errors='replace')
    assert 'GLINT warm 18/18 maps' in log
    assert len([m for m in now['maps'] if '4096x4096 mips 13/13' in m])==63
    data={int(f):[float(k),float(v)] for f,k,v in re.findall(r'FOLIO wrist (\d+) key ([\d.]+) pitch ([\d.]+)',log) if int(f)<150}
    assert len(data)==13 and max(v for k,v in data.values())==30
    def ease(t):
        t=min(1,max(0,t))
        return t*t*(3-2*t)
    for k,v in data.values():
        assert abs(v-30*ease((k-95)/26)*ease((157-k)/23))<.002
    entry=dict(edition=now['edition'],size=now['size'],module=now['module'],reference=ref['module'],
               screenshots=len(now['frames']),input_samples=80,pose_samples=80,mip_reads=63,rotation=data)
    return (a,ref),(b,now),entry

def animation():
    result=read(studio.R/'Saved/ImportReview/WristArc.json')
    assert len(result['checks'])==175 and not any(any(v) for v in result['checks'].values())
    for key in ('116','127','132','141'):
        for angle in ('0','30'):
            assert len(result['nail_facing'][key][angle])==5
    for f in ('127','132'):
        m=result['nail_facing'][f]
        assert min(np.array(m['30'][1:4])-m['0'][1:4])>.28
    for frame in (116,127,141):
        for deg in ((0,23,30,36) if frame==127 else (0,30)):
            filename=f'Wrist{frame}D{deg}'
            with Image.open(studio.S/f'frames/Blender/{filename}.png') as im:
                im.convert('RGB').save(P/f'{filename}.webp',lossless=True)
    projections=read(studio.R/'Saved/ImportReview/WristProjection.json')
    for frame,candidates in result['nail_facing'].items():
        for deg,facing in candidates.items():
            patches=projections[frame][deg]
            assert np.allclose([p['facing'] for p in patches],facing,atol=.0001)
            if deg=='30':
                assert all(p['inside'] for p in patches)
    save(P/'Projection.json',projections)
    save(P/'Arc.json',dict(poses=len(result['checks']),contacts=np.sum(list(result['checks'].values()),axis=0).tolist(),
                           nail_facing=result['nail_facing']))

def video(control,new):
    def source(d):return ['-framerate','24','-start_number','82','-i',str(d/'Saved/Screenshots/Rigger%04d.png')]
    for folder in (control,new):
        hashes=read(folder/'Result.json')['frames']
        for i in range(82,157):
            assert digest(folder/f'Saved/Screenshots/Rigger{i:04d}.png')==hashes[i]
    path=P/'Turn.mp4'
    subprocess.run([str(executable()),'-y','-v','error',*source(control),*source(new),
        '-filter_complex','[0:v]crop=960:1080:350:0[a];[1:v]crop=960:1080:350:0[b];[a][b]hstack',
        '-frames:v','75','-an','-threads','3','-c:v','libx264','-pix_fmt','yuv420p','-crf','14','-movflags','+faststart',str(path)],check=True)
    studio.event('Export','Folio / inspection','Glint on the left and the revised gesture on the right. Same moment and lens at 24 fps.',path,'Review')
def export_frame(frame,im,label):
    w,h=im.size
    box=tuple(round(v*w/1920) for v in (410,60,1210,1040))
    crop=im.crop(box)
    crop.save(P/f'{label}{frame}.webp',lossless=True)
    return np.asarray(im.crop(tuple(round(v*w/1920) for v in (720,536,856,641)))).mean((0,1)).round(2).tolist()

def examine(tag,base,label,frames):
    left,right,record=check(tag,base)
    colors={}
    for f in frames:
        before,after=picture(*left,f),picture(*right,f)
        colors[f]=[export_frame(f,before,label+'Before'),export_frame(f,after,label+'After')]
    record['patch_rgb']=colors
    if base=='BrineFullHD' and label=='Brine':
        assert record['screenshots']==480
        video(left[0],right[0])
    return record

if __name__=='__main__':
    if not __debug__:raise RuntimeError("Enable Python assertions for review")
    P.mkdir(exist_ok=True)
    animation()
    _,arm,bend=check('BrineArc','BrineFullHD')
    bend['patch_rgb']={i:export_frame(i,picture(*arm,i),'Bend') for i in (123,126,128,134)}
    results={'Bend':bend}
    for tag,base,label,frames in [
        ('BrineFinal','BrineFullHD','Brine',[96,116,123,126,128,134]),
        ('MarlFinal','MarlMarket','Marl',[96,123,128,134]),
        ('NativeArc','Native4K','Native',[126,128])]:
        record=examine(tag,base,label,frames)
        assert 'FOLIO sky 28.000' in (D/tag/'Run.log').read_text(errors='replace')
        assert record['screenshots']==(33 if label=='Native' else 480)
        results[label]=record
        print(label,record['patch_rgb'],flush=True)
    assert len({results[k]['module'] for k in ('Brine','Marl','Native')})==1
    save(P/'Game.json',results)
