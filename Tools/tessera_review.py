"""Rebuild the Tessera visual review from the original PNGs and Unreal logs."""
import json,re,sys,subprocess
from pathlib import Path
from PIL import Image
import numpy as np
import studio
from velum_capture import digest,check_hand_pixels
from movies import executable

R=studio.R
U=R/'Saved/ImportReview'
D=studio.S/'Tessera'
P=R/'Docs/Tessera'
sys.path.insert(0,str(R/'.agents/skills/unreal-import-fidelity/scripts'))
from pixels import measure
from compare import compare,slots

def load(f):return json.loads(f.read_bytes())
def store(f,x):f.write_bytes((json.dumps(x,indent=2,allow_nan=False)+'\n').encode())

def check_maps():
    from compare_maps import compare_map
    root=U/'Textures/Workshop'
    records=[]
    for stems,dest,src in [
        (['Albedo','Normal','Roughness'],'Rill/Ember','References/HandR/Maps'),
        ([k+s for k in ('Braid','Cistern') for s in ('Base','Normal','Masks')],'Tessera','Tessera'),
        ([k+s for k in ('Weft','Alloy','Grain') for s in ('Base','Normal','Masks')],'Player/Patina/Shared','Player/Patina')]:
        for stem in stems:
            name=stem+'.png'
            original=R/'Art'/src/name
            if src=='Player/Patina' and not original.is_file():
                # A fresh checkout can render the exported tiles but has no independent original.
                continue
            row=compare_map(original,root/dest/name)
            assert row['match'] and row['sizes'][0]==(4096,4096),row
            records.append(row)
    if len(records)==18:store(P/'Textures.json',records)
    print('Independently verified',len(records),'editor texture sources')

def native():
    d=D/'Native4K'
    info=load(d/'Result.json')
    ref=load(D/'BrineFullHD/Result.json')
    assert all(info[k]==ref[k] for k in ('module','mask','edition','poses','samples'))
    assert len(info['frames'])==480 and info['size']==[3840,2160]
    assert digest(d/'Run.log')==info['log']
    warm=re.search(r'GLINT warm 18/18 maps in ([\d.]+) ms',(d/'Run.log').read_text(errors='replace'))
    assert warm and len([s for s in info['maps'] if '4096x4096 mips 13/13' in s])==63
    crops={96:(1120,368,2280,1800),126:(1000,272,2280,1800),128:(1070,416,2280,1820),170:(930,1420,1770,2160),460:(2200,1100,3300,2160)}
    for i,box in crops.items():
        im=shot(d,info,i)
        im.crop(box).save(P/f'Native{i}.webp',lossless=True)
    store(P/'Native.json',dict(module=info['module'],preload_ms=float(warm[1]),size=info['size'],
        frames=480,crops=crops,source_sha256={i:info['frames'][i] for i in crops},maps=info['maps']))
    studio.event('Review','Tessera / native 4K','Lossless detail from Brine at full resolution.',P/'Native126.webp','Review')

def transfer():
    P.mkdir(exist_ok=True)
    p,q=U/'Dial.npy',U/'DialReturn.npy'
    a,b=np.load(p),np.load(q)
    x,y=slots(p),slots(q)
    geo=compare(a,b,[4096,4096],[x,y])
    assert geo['triangles']==[20604]*2 and not geo['reversed_faces']
    assert geo['uv0_texels']['max']<.001 and geo['position_mm']['max']<.001
    assert geo['changed_material_faces']==0 and len(geo['assignments'])==6
    # Negative control. A histogram alone would miss a face swap.
    j=next(i for i,v in enumerate(y) if v!=y[0])
    y[0],y[j]=y[j],y[0]
    wrong=compare(a,b,[4096,4096],[x,y])
    assert wrong.get('review') and wrong['changed_material_faces']==2
    pics={}
    for name in ['Center','Return','Low','High']:
        im=Image.open(studio.S/('frames/Blender/Tessera'+name+'.png')).convert('RGB')
        im.save(P/(name+'.webp'),lossless=True)
        pics[name]=np.asarray(im)
    a,b=pics['Center'],pics['Return']
    def foreground(x):return np.max(abs(x.astype(int)-x[0,0]),axis=2)>5
    result=measure(a,b,foreground(a))
    result['mask_disagreement']=int((foreground(a)^foreground(b)).sum())
    assert result['pixels']>380000 and result['mean_abs_rgb']<1 and result['mask_disagreement']<150
    frames=load(U/'Clearance.json')
    assert sum(map(len,frames.values()))==632 and not any(any(v) for seq in frames.values() for v in seq)
    store(P/'Transfer.json',dict(geometry=geo,blender=result,frames_clear={k:len(v) for k,v in frames.items()}))
    print('Round trip',result,flush=True)

def shot(folder,take,i):
    path=folder/f'Saved/Screenshots/Rigger{i:04d}.png'
    assert digest(path)==take['frames'][i]
    im=Image.open(path).convert('RGB')
    if i in (96,126):check_hand_pixels(i,im)
    return im

def control(edition):
    ref=studio.S/'Nacre'/(edition+'Windows')
    return ref if (ref/'Result.json').is_file() else D/(edition+'ControlWindows')

def game():
    evidence={}
    for name in ['Brine','Marl','GaugeWitness']:
        edition=name if name!='GaugeWitness' else 'Marl'
        folder=D/({'Brine':'BrineFullHD','Marl':'MarlMarket','GaugeWitness':'DialProof'}.get(name,name))
        ref=control(edition)
        a,b=[load(v/'Result.json') for v in (ref,folder)]
        assert all(a[k]==b[k] for k in ('samples','poses','size','mask','edition'))
        assert edition==b['edition'] and b['size']==([1920,1080] if edition=='Brine' else [1280,720])
        assert len(b['samples'])==len(b['poses'])==80 and len(b['frames'])==len(a['frames'])==480
        assert digest(folder/'Run.log')==b['log']
        maps=[s for s in b['maps'] if '4096x4096 mips 13/13' in s]
        assert len(maps)==63
        text=(folder/'Run.log').read_text(errors='replace')
        warm=re.search(r'GLINT warm 18/18 maps in ([\d.]+) ms',text)
        assert warm
        pace={int(f):[float(x),float(y)] for f,x,y in re.findall(r'TESSERA pace (\d+) input ([\d.]+) dial ([\d.]+)',text)}
        assert .25<max(v[1] for v in pace.values())<=1
        evidence[name]=dict(module=b['module'],reference=a['module'],frames=len(b['frames']),size=b['size'],
            preload_ms=float(warm[1]),matched_samples=len(b['samples']),matched_garment_poses=len(b['poses']),maps=maps,pace=pace)
        if name==edition:
            for i in [96,126,170,210,460]:
                for tag,root,info in [('Before',ref,a),('After',folder,b)]:
                    shot(root,info,i).save(P/f'{name}{tag}{i}.webp',quality=98,method=4)
            studio.event('Review',name+' / lining and dial','Same input in two Windows builds.',P/f'{name}After170.webp','Review',P/f'{name}Before170.webp')
        else:
            actual=D/'MarlMarket'
            c=load(actual/'Result.json')
            assert c['module']==b['module'] and pace[170][1]>.99 and evidence['Marl']['pace'][170][1]<.01
            im=shot(folder,b,170)
            im.save(P/'Witness.webp',quality=98,method=4)
            regions=[np.array(pic.crop((411,602,473,654)),dtype=int) for pic in (shot(actual,c,170),im)]
            # The enamel, not the hands or scene. Test both sides of the pivot.
            diff=np.max(abs(regions[0]-regions[1]),axis=2)
            counts=[int((patch>45).sum()) for patch in (diff[:,:29],diff[:,33:])]
            print('Dial change',counts,flush=True)
            assert min(counts)>15
            evidence[name]['changed_pixels_over_45']=counts
    store(P/'Game.json',evidence)
    path=P/'Tessera.mp4'
    subprocess.run([str(executable()),'-v','error','-y','-framerate','24','-start_number','74',
        '-i',str(D/'BrineFullHD/Saved/Screenshots/Rigger%04d.png'),'-frames:v','148','-an','-threads','3',
        '-c:v','libx264','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',str(path)],check=True)
    studio.event('Export','Tessera / market','Brine, first person. Original Windows capture at 1080p.',path,'Review')

if __name__=='__main__':
    assert __debug__
    if '--maps' in sys.argv:check_maps()
    elif '--native' in sys.argv:native()
    elif '--game-only' not in sys.argv:transfer()
    if '--windows' in sys.argv or '--game-only' in sys.argv:game()
