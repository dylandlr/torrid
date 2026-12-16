"""Assembled cartridge QA. Open generated blends with drivers but no autorun.

blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P Tools/check_cassette.py -- [--step 1] [--mount Dew 0 .26 .849 .260]
Use --survey for the first pass. A mount override only transforms the
analysed vertices in memory. No blend, source, preview or import is modified.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT=Path(__file__).resolve().parents[1]/'Art/Service/Rigged'
CODES=('Dew','Sweep','Porter','Mole')

def read(seq,key,dtype):
    result=np.empty((len(seq),3),dtype=dtype)
    seq.foreach_get(key,result.ravel())
    return result

class Shape:
    def __init__(self,obj):
        self.obj=obj
        self.name=obj.name.split(' | ')[1] if ' | ' in obj.name else obj.name.split(' / ')[-1]
        assert not obj.modifiers and obj.data.shape_keys is None, obj.name
        self.v=read(obj.data.vertices,'co',np.float32).astype(float)
        self.f=read(obj.data.loop_triangles,'vertices',np.int32)
        self.previous=None
        self.tree=None
    def update(self,scale=1.,offset=0.):
        transform=np.array(self.obj.matrix_world)
        if np.array_equal(transform,self.previous):return
        self.previous=transform
        self.tree=None
        self.p=(self.v@transform[:3,:3].T+transform[:3,3])*scale+offset
        self.lo=self.p.min(0)
        self.hi=self.p.max(0)
    def bvh(self):
        if self.tree is None:
            self.tree=BVHTree.FromPolygons(self.p.tolist(),self.f.tolist(),all_triangles=True)
        return self.tree

def check(code,step,mount=None,refresh=False,survey=False):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/(code+'.blend')),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(0)
    def meshes(node):
        return [Shape(o) for o in scene.objects[node].children_recursive if o.type=='MESH']
    housing=meshes('Casing')
    works=meshes('Gear cassette')
    assert len(housing)>1 and len(works)==7,'Missing final casing or cartridge for '+code
    body=next(x for x in works if x.name=='Cartridge')
    body.update()
    base=body.previous[:3,3]
    rad=(body.hi[0]-body.lo[0])/(.966*2)
    # The casting origin is always the nominal centre, and the rear
    # annulus spans +/- .966 R on both X and Z.
    rad=round(float(rad),5)
    if refresh:
        sys.path.insert(0,str(ROOT.parents[2]/'Tools'))
        import works_clock
        holder=scene.objects['Gear cassette']
        def drive(obj,key,index,expr):
            d=obj.driver_add(key,index).driver
            v=d.variables.new()
            v.name='t'
            v.type='SINGLE_PROP'
            v.targets[0].id=holder.parent
            v.targets[0].data_path='["Phase"]'
            d.expression=expr
        for obj in tuple(holder.children):bpy.data.objects.remove(obj,do_unlink=True)
        works_clock.build(code,holder,tuple(base),rad,bpy.data.materials,drive)
        scene.frame_set(0)
        works=meshes('Gear cassette')
        body=next(x for x in works if x.name=='Cartridge')
    posts=list(body.obj.get('Axial posts (mm)',[]))
    triangles=sum(len(x.f) for x in works)
    print('Triangles',triangles,'rear standoffs (mm)',posts,flush=True)
    if not survey:assert triangles<=50000 and len(posts)==4,code
    if mount is None:mount=(*base,rad)
    target=np.array(mount[:3],float)
    r=mount[3]
    ratio=r/rad
    delta=target-base*ratio
    body.previous=None
    print('MOUNT',code,tuple(round(float(v),6) for v in (*base,rad)),'testing',tuple(round(float(v),6) for v in mount),flush=True)
    hits=defaultdict(list)
    tests=0
    links=[]
    rear=[]
    input_gear=next(x for x in works if x.name=='Winding')
    frames=sorted(set(range(0,241,step))|{240})
    for frame in frames:
        scene.frame_set(frame)
        if frame==0:
            for obj in scene.objects:
                if obj.animation_data:
                    assert all(d.driver.is_valid for d in obj.animation_data.drivers),obj.name
        for s in housing:s.update()
        for c in works:c.update(ratio,delta)
        if not survey:
            for j,left in enumerate(works):
                for right in works[j+1:]:
                    assert not left.bvh().overlap(right.bvh()),(code,frame,left.name,right.name)
        assert abs(input_gear.obj.rotation_euler.y+frame*np.pi/60.)<2e-5,'Inactive drive'
        if not frame:
            # Bolt directions on the tie rods. These six distances estimate
            # the length of a standoff needed from the backing plate to the
            # first enclosure wall at rest, measured radially in X/Z.
            for theta in np.arange(6)*np.pi/3.+np.pi/6.:
                direction=np.array((np.cos(theta),0.,np.sin(theta)))
                start=target+(np.array((0.,.417,0.))+.966*direction)*r
                distances=[]
                for s in housing:
                    q,n,i,d=s.bvh().ray_cast(start,direction)
                    if i is not None:distances.append((d,s.name))
                links.append((round(1000*min(distances)[0],2),min(distances)[1]) if distances else None)
                start=target+(.930*direction+np.array((0.,.502,0.)))*r
                distances=[]
                for s in housing:
                    q,n,i,d=s.bvh().ray_cast(start,(0.,1.,0.))
                    if i is not None:distances.append((d,s.name))
                rear.append((round(1000*min(distances)[0],2),min(distances)[1]) if distances else None)
            if survey:
                print(code,'axial mount spans (+30 to +330 degrees), mm',rear,flush=True)
                print(code,'radial shell spans at bolts (+30 to +330 degrees), mm',links,flush=True)
            if posts:
                shell=next(x for x in housing if x.name=='shell').bvh()
                # Measure sampled flange clearance at vertices.
                # The 0.59 R plane is behind the winding arbor: only the
                # mounting feet may reach farther back into the case.
                back=body.p[(body.p[:,1]-target[1])>.59*r]
                gaps=[]
                for j in (0,2,3,5):
                    angle=np.pi/6+j*np.pi/3.
                    point=target+np.array((np.cos(angle),0.,np.sin(angle)))*.93*r
                    vertices=back[np.linalg.norm((back-point)[:,[0,2]],axis=1)<.06*r]
                    assert len(vertices)>0
                    d=min(shell.find_nearest(pt)[3] for pt in vertices)
                    gaps.append(round(float(d*1000),3))
                print(code,'nearest flange vertices to static hull, mm',gaps,flush=True)
        for s in housing:
            for c in works:
                tests+=1
                if np.any(s.lo>c.hi) or np.any(c.lo>s.hi):continue
                pairs=s.bvh().overlap(c.bvh())
                if not pairs:continue
                touch=c.p[c.f[np.unique(np.array(pairs)[:,1])]].reshape(-1,3)
                hits[s.name,c.name].append((frame,len(pairs),touch.min(0),touch.max(0)))
    count=0
    for (shell,part),v in sorted(hits.items()):
        count+=len(v)
        kind='MOUNT' if part=='Cartridge' else 'MOVING'
        bounds=[tuple(round(float(y)*1000) for y in x) for x in (np.min([x[2] for x in v],0),np.max([x[3] for x in v],0))]
        print(code,kind,part,'against',shell,len(v),'poses','first',v[0][0],'max triangle pairs',max(x[1] for x in v),'region mm',bounds,flush=True)
    if not survey:print(code,len(works)*(len(works)-1)//2*len(frames),'internal pairs clear')
    print(code,tests,'pairs over',len(frames),'poses;',count,'intersections',flush=True)
    return count

def main():
    p=argparse.ArgumentParser()
    p.add_argument('codes',nargs='*')
    p.add_argument('--step',type=int,default=1)
    p.add_argument('--mount',nargs=5,action='append',default=[])
    p.add_argument('--refresh',action='store_true',help='In-memory preview using the latest works_clock.py')
    p.add_argument('--survey',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    assert args.step>0
    mounts={row[0]:tuple(map(float,row[1:])) for row in args.mount}
    issues=0
    for code in args.codes or CODES:
        assert code in CODES
        issues+=check(code,args.step,mounts.get(code),args.refresh,args.survey)
    if not args.survey:assert not issues,issues

if __name__=='__main__':main()
