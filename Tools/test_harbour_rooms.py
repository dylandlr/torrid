"""Check the 24 business entries, return paths and furnished rooms.

Run python -B Tools/test_harbour_rooms.py on the game assets.  The optional
--authoring switch builds just the 25 meshes in Blender memory, with no export.
"""
from pathlib import Path
import json,struct,zlib,sys
from math import dist
ROOT=Path(__file__).resolve().parents[1]
CITY=ROOT/'Content/Models'
if '--authoring' in sys.argv:
    import city as editor
import numpy as np
from scipy.ndimage import label

def assets(city):
    names={'WdsSigns'}|{'WdsParlour'+str(i) for i in range(24)}
    if '--authoring' in sys.argv:
        import harbour_rooms as generator
        if 'harbour' in city:
            # The final 24 rectangles belong to the brass entrance columns.
            assert len(city['harbour'])==24
            del city['passages'][-1]['walls'][-24:]
        editor.city=city
        generator.build(editor)
        m={}
        for obj in editor.bpy.context.scene.objects:
            if obj.name not in names:continue
            mesh=obj.data
            mesh.calc_loop_triangles()
            vertices=np.empty((len(mesh.vertices),3),np.float32)
            faces=np.empty((len(mesh.loop_triangles),3),np.int32)
            mesh.vertices.foreach_get('co',vertices.ravel())
            mesh.loop_triangles.foreach_get('vertices',faces.ravel())
            m[obj.name]=vertices[faces]
        assert set(m)==names
        return m
    groups={}
    with (CITY/'Streets.tide').open('rb') as stream:
        magic,n=struct.unpack('<4si',stream.read(8))
        assert magic==b'VEY1'
        for _ in range(n):
            raw,style,x,y,z,size,packed=struct.unpack('<16si3fii',stream.read(40))
            name=raw.rstrip(b'\0').decode('ascii')
            if name not in names:
                stream.seek(packed,1)
                continue
            assert (x,y,z)==(35000.,0.,0.)
            verts=np.frombuffer(zlib.decompress(stream.read(packed)),dtype='<f4').reshape(-1,3,18)
            assert verts.nbytes==size and np.isfinite(verts).all()
            groups.setdefault(name,[]).append(verts[:,:,[1,0,2]]*.01)
        assert not stream.read(1)
    assert set(groups)==names,names-set(groups)
    return {k:np.concatenate(v) for k,v in groups.items()}

def sweep(room,a,b):
    # Identical pawn radius and border clearance to StreetMove / ReadHouses.
    l,t,r,u=room['bounds']
    points=np.linspace(a[:2],b[:2],max(2,int(dist(a,b)*50)+2))
    x,y=points.T
    assert min(x)>l+.24 and min(y)>t+.24 and max(x)<r-.24 and max(y)<u-.24
    for x0,y0,x1,y1 in room['walls']:
        assert not ((x>x0-.23)&(y>y0-.23)&(x<x1+.23)&(y<y1+.23)).any(),(room['id'],a,b,x0,y0,x1,y1)

def footprint(room):
    x0,y0,x1,y1=room['bounds']
    x,y=np.meshgrid(np.arange(x0+.25,x1-.24,.05),np.arange(y0+.25,y1-.24,.05))
    free=np.ones(x.shape,bool)
    for l,b,r,t in room['walls']:
        free&=~((x>l-.23)&(x<r+.23)&(y>b-.23)&(y<t+.23))
    labels,count=label(free)
    u,v=room['spawn'][:2]
    start=labels.flat[np.argmin((x-u)**2+(y-v)**2)]
    assert start
    reachable=labels==start
    m2=reachable.sum()*.0025
    assert m2>28 and m2>free.sum()*.00232,(room['id'],m2,free.sum()*.0025)
    for sign in (-1,1):
        assert ((x-u)*sign>2).any()
        assert (reachable & ((x-u)*sign>2)).any(),(room['id'],'side bay')
    return m2

def test():
    city=json.loads((CITY/'Streets.json').read_text(encoding='utf-8-sig'))
    mesh=assets(city)
    street=city['passages'][-1]
    rooms=city['harbour']
    assert street['id']=='loft99_1' and len(rooms)==24
    for key in ('name','title','desc','id'):
        assert len(set(row[key] for row in rooms))==24,key
    total=0.
    signs=mesh['WdsSigns'].reshape(-1,3)
    for i,row in enumerate(rooms):
        n=i//4
        assert (row['id'],row['home'],row['other'],row['shop'],row['level'],row['sign'])==('loft99_'+str(i+2),99,n,i,5,1)
        assert len(row['desc'])>60 and len(row['lights'])>=3
        assert 5<=len(row['walls'])<=12
        door=row['door']
        outside=row['return']
        centre=[214 if n%2==0 else 266,34-34*(n//2),1.67]
        bend=[outside[0],centre[1],1.67]
        sweep(street,centre,bend)
        sweep(street,bend,outside)
        assert 1.<dist(door,outside)<1.49
        assert np.linalg.norm(signs-np.asarray(door),axis=1).min()<.20
        assert any(l-.03<door[0]<r+.03 and b-.03<door[1]<t+.03 for l,b,r,t in street['walls'])
        spawn=row['spawn']
        target=row['focus']
        near=[target[0],target[1]-1.18,1.67]
        assert 1.<dist(row['lift'],spawn)<1.50 and 1.<dist(target,near)<1.50
        sweep(row,spawn,near)
        sweep(row,near,spawn)
        total+=footprint(row)
        triangles=mesh['WdsParlour'+str(i)]
        assert len(triangles)>4000
        low,high=triangles.min(axis=1),triangles.max(axis=1)
        occupied=((low[:,2]<1.96)&(high[:,2]>.09)&(low[:,0]<spawn[0]+.56)&
                  (high[:,0]>spawn[0]-.56)&(low[:,1]<near[1]+.24)&(high[:,1]>spawn[1]-.24))
        assert not occupied.any(),(i,'render collision',triangles[occupied][0])
        assert np.linalg.norm(triangles.reshape(-1,3)-np.asarray(target),axis=1).min()<.21
        assert np.linalg.norm(triangles.reshape(-1,3)-np.asarray(row['lift']),axis=1).min()<.32
    print('PASS 24 thresholds, street approaches, visible controls, 48 interior walks and both side bays per room.')
    print(f'PASS {sum(map(len,mesh.values())):,} triangles in 25 meshes and {total:,.2f} square metres of connected interior floor at 5 cm resolution.')

if __name__=='__main__':test()

