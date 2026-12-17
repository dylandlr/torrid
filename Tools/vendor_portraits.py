"""Matched head portraits of the derived vendor variants, for the rubric. Workbench render, no generation.

blender -b Art/Cast/Sef/Sef.blend -P Tools/vendor_portraits.py -- Sef
"""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
import numpy as np
R=Path(bpy.data.filepath).resolve().parents[3]
actor=sys.argv[sys.argv.index('--')+1]
OUT=R/'Saved/Studio/Vendors';OUT.mkdir(parents=True,exist_ok=True)
S=bpy.context.scene
obj=next(o for o in S.objects if o.type=='MESH');rig=obj.find_armature();rig.data.pose_position='REST'
mesh=obj.data;n=len(mesh.vertices)
co=np.zeros(n*3,np.float32);mesh.vertices.foreach_get('co',co);co=co.reshape(-1,3)
# Camera: the 2.5 m counter view brought to a head crop, front and three-quarter.
head=co[co[:,2]>co[:,2].max()-28.]
c=head.mean(axis=0)
cam_data=bpy.data.cameras.new('Portrait');cam=bpy.data.objects.new('Portrait',cam_data);S.collection.objects.link(cam)
cam_data.lens=85;S.camera=cam
S.render.engine='BLENDER_WORKBENCH';S.display.shading.light='STUDIO';S.display.shading.color_type='MATERIAL'
S.render.resolution_x=640;S.render.resolution_y=640;S.render.image_settings.file_format='PNG'
recipes={'V0':None};recipes.update(json.loads((R/'Art/Vendors/recipes.json').read_text()))
# Recipes copied from the derivation so the portrait matches the export.
def ease(a,lo,hi):
    t=np.clip((a-lo)/max(1e-6,(hi-lo)),0,1);return t*t*(3-2*t)
weight=np.zeros(n,np.float32)
names={'head':1.,'jaw':1.,'lip':1.,'brow_L':1.,'brow_R':1.,'lidHigh_L':1.,'lidHigh_R':1.,'lidLow_L':1.,'lidLow_R':1.,'smile_L':1.,'smile_R':1.,'neck':.35}
index={g.index:names[g.name] for g in obj.vertex_groups if g.name in names}
for v in mesh.vertices:
    w=0.
    for g in v.groups:
        if g.group in index:w=max(w,g.weight*index[g.group])
    weight[v.index]=min(1.,w)
hv=co[weight>.5];centre=hv.mean(axis=0);top=hv[:,2].max();bottom=hv[:,2].min();front=hv[:,1].min();height=top-bottom
lipGroup=obj.vertex_groups['lip'].index
lipw=np.zeros(n,np.float32)
for v in mesh.vertices:
    for g in v.groups:
        if g.group==lipGroup:lipw[v.index]=g.weight
lips=lipw>.3
lipZ=float(co[lips][:,2].mean())
def deform(r):
    p=co.copy();d=p-centre;w=weight[:,None]
    above=ease(p[:,2],centre[2],top)[:,None]
    p[:,0:1]+=d[:,0:1]*(r['skull']-1.)*w*(.5+.5*above)
    # Climb 2: the jaw and chin ramp starts under the lips, and the lips themselves hold still, so the mouth never splits.
    below=ease(-p[:,2],-(lipZ-1.),-bottom)
    below[lips]=0.
    below=below[:,None]
    p[:,2:3]-=height*.06*(r['jaw']-1.)*below*w*4.
    p[:,1:2]-=r['chin']*.6*below*w
    nose=ease(-p[:,1],-centre[1]+(front-centre[1])*.55,-front)*ease(-np.abs(p[:,0]-centre[0]),-3.,-.6)*ease(p[:,2],centre[2]-height*.22,centre[2]+height*.05)*ease(-p[:,2],-(centre[2]+height*.2),-(centre[2]-height*.3))
    p[:,1:2]-=(r['nose']-1.)*1.6*nose[:,None]*w
    brow=ease(p[:,2],centre[2]+height*.02,centre[2]+height*.14)*ease(-p[:,2],-(centre[2]+height*.26),-(centre[2]+height*.1))*ease(-p[:,1],-centre[1]+(front-centre[1])*.3,-front)
    p[:,1:2]-=(r['brow']-1.)*1.0*brow[:,None]*w
    cheek=ease(-p[:,2],-(centre[2]+height*.05),-(centre[2]-height*.25))*ease(np.abs(p[:,0]-centre[0]),1.,6.)
    p[:,0:1]+=np.sign(p[:,0:1]-centre[0])*(r['cheek']-1.)*1.4*cheek[:,None]*w
    return p
for name,r in recipes.items():
    p=co if r is None else deform(r)
    mesh.vertices.foreach_set('co',p.ravel());mesh.update()
    for view,(dx,dy) in (('front',(0.,-1.)),('quarter',(-.7,-.72))):
        pos=Vector((c[0]+dx*70.,c[1]+dy*70.,c[2]+2.));cam.location=pos
        cam.rotation_euler=(Vector((c[0],c[1],c[2]))-pos).to_track_quat('-Z','Y').to_euler()
        S.render.filepath=str(OUT/f'{actor}{name}_{view}.png');bpy.ops.render.render(write_still=True)
    print('PORTRAIT',actor,name,flush=True)
mesh.vertices.foreach_set('co',co.ravel())
print('PORTRAITS_DONE',actor)
