from pathlib import Path
import bpy,bmesh,sys,os,json,hashlib,numpy as np,math
from mathutils import Vector as V
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
D=R/'Art/Player/Kohl'
T=[0,.022,.05,.09,.15,.24,.34,.44,.54,.65,.76,.84,.90,.95,1.]
def data(k):
 p=np.empty((len(k.data),3),'f'); k.data.foreach_get('co',p.ravel());return p
def run(ed):
 d=D/ed;d.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Player/Loom'/ed/'Sculpt.blend'),load_ui=False)
 bpy.context.preferences.filepaths.save_version=0
 face=bpy.data.objects['SK_Rigger_Loom'];rig=face.parent;mesh=face.data;keys=mesh.shape_keys.key_blocks
 p=data(keys[0]);x,y,z=p.T
 man=ed=='Brine'
 ex,ez,front,radius,wd=(2.908,165.53,-8.06,1.235,1.065) if man else (3.156,165.25,-9.83,1.3,1.185)
 mesh.materials.append(bpy.data.materials.new('Fold'))
 fold=mesh.materials.find('Fold')
 bm=bmesh.new();bm.from_mesh(mesh)
 bm.verts.ensure_lookup_table()
 vs=list(bm.verts)
 layers=dict(bm.verts.layers.shape.items());assert len(layers)==39
 uv=bm.loops.layers.uv.active
 kill=[]
 # compare projected opening against hand-measured canthus and apex landmarks
 # in the original 2048px illustrations. Positive u is away from the nose.
 for sign,s in ((-1,'L'),(1,'R')):
    base,=np.where((np.linalg.norm(p-[sign*(ex+wd),front+.27-.094,ez+.045],axis=1)<.002))[0]
    ring=vs[base:base+1440]
    assert len(ring)==1440 and all(v.link_faces[0].material_index==1 for v in ring)
    kill+=vs[base+1440:base+1776]
    row=(0 if man else 2)+(1 if sign>0 else 0)
    faces=set(f for v in ring for f in v.link_faces)
    assert len(faces)==96*14*2
    for f in faces:
        f.material_index=fold
        wrap=any((v.index-base)%96==95 for v in f.verts)
        for l in f.loops:
            j,i=divmod(l.vert.index-base,96)
            l[uv].uv=((i if i or not wrap else 96)/96.,1-(1024*row+64+896*T[j])/4096)
    # Preserve the diameter of the iris. Extend only the outer sclera to
    # support the longer temporal corner. Fade to zero at the cornea.
    for v in vs[base-3331:base]:
        if not any(f.material_index in [2,3,4] for f in v.link_faces):continue
        for k in layers.values():
            q=v[k].copy()
            u=sign*q.x-ex
            q.x+=sign*np.sign(u)*max(0.,abs(u)-.735)*.31
            v[k]=q
        v.co=v[layers['Basis']]
    for j,t in enumerate(T):
        for i in range(96):
            v=ring[96*j+i]
            phi=i*math.tau/96
            u,h=math.cos(phi),math.sin(phi)
            a=abs(h)
            # Reference positions in cm relative to the pupil, fit at rest.
            inner,outer=(-.292,-.165) if man else (-.365,-.098)
            cant=(outer+inner)/2+u*(outer-inner)/2
            upper=(.306 if man else .424)-.049*u+.034*math.sin(phi*3+.3)
            lower=(-.496 if man else -.553)+.064*u
            span=a**(1.64 if h>0 else 1.57)
            apex=upper if h>=0 else lower
            margin=cant+(apex-cant)*span
            closed=cant-.075*a*a-.043*h
            opening=margin
            # Retain enough room beside the tear duct. The shadowed inner
            # corner rests further back than the central tear film.
            w=(1.246 if man else 1.365)+.028*u
            dx=(w-wd)*u
            oldedge=.045*u+h*(.402 if h>=0 else .352)*(1-.125*u)*a**.37
            oldclosed=.045*u-.102*h*h-.041*h
            taper=(1-t)**1.27
            # Construct a sharper sulcus with a small roll on the margin.
            sulcus=(.047*math.exp(-((t-.435)/.095)**2)-.023*math.exp(-((t-.216)/.09)**2)) if h>=0 else (.026*math.exp(-((t-.45)/.11)**2)-.018*math.exp(-((t-.228)/.125)**2))
            def adjust(point,blink):
                q=point.copy()
                q.x+=sign*dx*taper
                q.z+=((closed-oldclosed) if blink else (opening-oldedge))*taper
                q.y+=sulcus*a+.074*(u**4)*taper
                if t<.5:
                    # Globe support for the changed opening. Only offset where
                    # the new surface would pierce the ocular shell.
                    ax=abs(abs(q.x)-ex)
                    rx=min(ax,.735)+max(0.,ax-.735)/1.31
                    rz=q.z-ez
                    d2=rx*rx+rz*rz
                    if d2<radius**2:
                        surface=front+radius-math.sqrt(radius**2-d2)-.09*max(0,1-d2/.48)**2
                        q.y=min(q.y,surface-.045)
                return q
            basis=v.co.copy()
            new=adjust(basis,False)
            change=new-basis
            for name,k in layers.items():
                v[k]=adjust(v[k],True) if name=='Lid'+s else v[k]+change
            v.co=new
 # Remove only the obsolete, straight lashes on the original lid.
 assert len(kill)==672 and all(v.link_faces[0].material_index==1 for v in kill)
 bmesh.ops.delete(bm,geom=kill,context='VERTS')
 bm.normal_update()
 bm.to_mesh(mesh);bm.free();mesh.update()
 mesh.color_attributes.active_color=mesh.color_attributes['Base']
 face.name=mesh.name='SK_Rigger_Kohl'
 assert mesh.has_custom_normals
 # Gentle flesh on the lower cheek, a softer temple transition and a
 # fuller vermilion for Marl. The neck seam and cranial anchor stay fixed.
 p=data(keys[0]);x,y,z=p.T
 weight=np.clip((-y-1.)/4.,0,1)
 cheek=np.exp(-((z-160.1)/3.)**2-((abs(x)-4.72)/2.18)**2)*weight
 dx=np.sign(x)*cheek*(.085 if man else .275)
 dy=-cheek*(.05 if man else .114)
 lip=(z-158.92)*np.exp(-((z-158.92)/1.31)**2-(x/2.4)**4)*weight
 dz=lip*(.038 if man else .137)
 delta=np.column_stack((dx,dy,dz)).astype('f')
 for k in keys:
    k.data.foreach_set('co',(data(k)+delta).ravel())
 mesh.vertices.foreach_set('co',(p+delta).ravel())
 mesh.update()
 print('FOLD',ed,len(mesh.vertices),len(mesh.polygons),len(keys),flush=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'Fold.blend'),compress=True)
for ed in ['Brine','Marl']:run(ed)
