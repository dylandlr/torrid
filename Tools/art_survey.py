"""Read the shipped geometry streams and source maps. No editor, writes only Art/Survey.*.
Density is a geometric mean across UV axes. The median is area weighted. The half-UV
simulation follows the runtime vertex packing. No mip/anisotropy/camera prediction.
"""
import csv, json, struct, zlib, re
import numpy as np
from pathlib import Path
from PIL import Image
from collections import defaultdict,Counter
from hashlib import sha256
root=Path(__file__).resolve().parents[1]
art=root/'Art'
def size(p):
    with Image.open(p) as im:return im.size
styles=['Stone','Metal','Marble','Light','Wood','Brocade','Crag','Granite','Velvet']
stem='worn_cracked_plaster metal_plate marble_01 - lacquered_cherry_wood quatrefoil_jacquard_fabric rock_face_03 granite_tile_02 velour_velvet'.split()
maps={s:size(art/(p+'_diff_2k.jpg')) for s,p in zip(styles,stem) if s!='Light'}
images=[]
def note(p,purpose):
    w,h=size(p)
    images.append(dict(path=p.relative_to(root).as_posix(),role=purpose,width=w,height=h,floor=min(w,h)>=1024))
for p in sorted(art.glob('*_2k.jpg')):note(p,'world')
for p in sorted((root/'Content'/'Story').glob('*.png')):note(p,'story')
for p in sorted((art/'Figures').glob('*.png')):
    if p.stem.endswith(('Color','ORM')):note(p,'sculpt')
    elif p.stem in ('Mara','Iona','Keeper','Sef'):note(p,'portrait blend')
for p in sorted((art/'Drought').glob('T_*.png')):note(p,'workshop')
for p in sorted((art/'FirstPerson').glob('T_Dermis_*.png')):note(p,'hand detail')
def get(source):
    with source.open('rb') as f:
        magic,n=struct.unpack('<4si',f.read(8))
        if magic==b'VEY1':
            for _ in range(n):
                tag,i,_,_,_,s,c=struct.unpack('<16si3fii',f.read(40))
                data=zlib.decompress(f.read(c))
                assert len(data)==s and 0<=i<len(styles)
                mesh=np.frombuffer(data,dtype='<f4').reshape(-1,3,18)
                yield tag.strip(b'\0').decode(),styles[i],mesh[:,:,:3],mesh[:,:,9:11]
        elif magic==b'FIG1':
            count,_=struct.unpack('<if',f.read(8))
            vertices=np.frombuffer(f.read(n*32),dtype='<f4').reshape(n,8)
            indices=np.frombuffer(f.read(count*4),dtype='<i4').reshape(-1,3)
            assert indices.min()>=0 and indices.max()<n
            m=vertices[indices]
            key=source.stem
            maps[key]=size(art/'Figures'/(key+'Color.png'))
            yield key,key,m[:,:,:3],m[:,:,6:8]
        else:raise ValueError(magic)
        assert not f.read(1)
def report(name,part,style,pos,uv):
    assert np.isfinite(pos).all() and np.isfinite(uv).all()
    result=dict(file=name,part=part,slot=style,triangles=len(pos),median_px_m='',under512_pct='',uv_collapse='',half_collapse='',m2='')
    a,b=pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]
    area=np.linalg.norm(np.cross(a,b),axis=1)/20000.
    result['m2']=round(float(area.sum()),4)
    if style=='Light':return result
    def det(u):
        a,b=u[:,1]-u[:,0],u[:,2]-u[:,0]
        return np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])
    da=det(uv)
    q=det(uv.astype('<f2').astype('<f4'))
    result['uv_collapse']=int((da==0).sum())
    result['half_collapse']=int((q==0).sum())
    if not area.sum():return result
    density=np.sqrt(q.astype('f8')*np.prod(maps[style])/(2*np.maximum(1.e-12,area)))
    ix=np.argsort(density)
    cdf=np.cumsum(area[ix],dtype='f8')
    result['median_px_m']=round(float(density[ix[np.searchsorted(cdf,cdf[-1]*.5)]]),1)
    result['under512_pct']=round(100*float(area[density<512].sum()/area.sum()),2)
    return result
data=[]
models=[]
for src in sorted((root/'Content'/'Models').glob('*.tide')):
    rows=[report(src.name,*block) for block in get(src)]
    data.extend(rows)
    m=dict(file=src.name,sha256=sha256(src.read_bytes()).hexdigest(),sections=len(rows),parts=len(set(r['part'] for r in rows)),
           triangles=sum(r['triangles'] for r in rows),uv=sum(r['uv_collapse'] or 0 for r in rows),half=sum(r['half_collapse'] or 0 for r in rows),
           low=sum(1 for r in rows if r['median_px_m']!='' and r['median_px_m']<512))
    models.append(m)
    print(src.name,m['sections'],m['triangles'],m['uv'],m['half'],m['low'])
with (art/'Survey.csv').open('w',newline='',encoding='utf-8') as f:
    out=csv.DictWriter(f,fieldnames=list(data[0]))
    out.writeheader()
    out.writerows(data)
bg=(root/'Source/Torrid/Borough.cpp').read_text(encoding='utf-8-sig')
s=re.search(r'const double Repeat=Style==6\?([\d.]+):Style==4\?([\d.]+):Style==1\?([\d.]+):([\d.]+);',bg)
assert s,'Review the current generated UV periods'
period=list(map(float,s.groups()))
region=[]
for index,label in enumerate(styles):
    if label=='Light': continue
    r=period[{6:0,4:1,1:2}.get(index,3)]
    region.append(dict(slot=label,metres=r,nominal_min_px_m=round(min(maps[label])/r)))
result=dict(source_images=images,models=models,region=region)
(art/'Survey.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(len(data),'sections;',len(images),'source maps;', [i['path'] for i in images if not i['floor']])

