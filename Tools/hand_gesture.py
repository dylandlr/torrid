"""Build a non-destructive gesture study from the artist's Hand R GLB.
Run with Blender in background, factory settings and automatic scripts disabled.
"""
from pathlib import Path
import math,json,hashlib
import bpy
from mathutils import Vector,Quaternion
R=Path(__file__).resolve().parents[1]
source=R/'Art/References/HandR'
dest=R/'Art/HandStudy'
dest.mkdir(exist_ok=True)
output=R/'Saved/Studio/frames/Blender'
output.mkdir(exist_ok=True,parents=True)
meta=json.loads((source/'Reference.json').read_text())
ref=source/'Hand-R.glb'
assert hashlib.sha256(ref.read_bytes()).hexdigest()==meta['files'][ref.name]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ref),bone_heuristic='BLENDER',import_pack_images=True)
sc=bpy.context.scene
for obj in sc.objects:
    if obj.type=='MESH' and len(obj.data.polygons)<256:obj.hide_render=True
rig,=[o for o in sc.objects if o.type=='ARMATURE']
mesh,=[o for o in sc.objects if o.type=='MESH' and len(o.data.polygons)==56416]
pb=rig.pose.bones
assert set(pb.keys())==set(meta['bones'][0]) and len(mesh.data.polygons)==56416
assert any(m.type=='ARMATURE' and m.object==rig for m in mesh.modifiers)
# Names describe correspondence only. The older proxy's thumb is on the other
# side of its local basis. Do not copy the raw rotation components across it.
bones={'Forearm.R':'lowerarm.R','Hand.R':'hand.R'}
for n in ('Index','Middle','Ring','Little','Thumb'):
    target='pinky' if n=='Little' else n.lower()
    if n!='Thumb':bones[n+'.Metacarpal.R']='meta_'+target+'.R'
    for i in (1,2,3):bones[f'{n}.0{i}.R']=f'{target}_0{i}.R'
assert set(bones)==set(pb.keys())
sc.render.fps=60;sc.frame_start=1;sc.frame_end=145
sc.render.resolution_x=832;sc.render.resolution_y=960;sc.render.resolution_percentage=100
sc.render.engine='CYCLES';sc.cycles.samples=14;sc.cycles.use_denoising=True
sc.render.threads_mode='FIXED';sc.render.threads=3
sc.world=bpy.data.worlds.new('Gallery')
sc.world.color=(.021,.033,.039)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.image_settings.file_format='PNG'
def key(name,x=0,y=0,z=0):
    b=pb[name];b.rotation_mode='QUATERNION'
    b.rotation_quaternion=Quaternion((1,0,0),math.radians(x))@Quaternion((0,1,0),math.radians(y))@Quaternion((0,0,1),math.radians(z))
    b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
def ease(t):
    t=max(0.,min(1.,t))
    return t*t*t*(10.+t*(-15+6*t))
for frame in range(1,146):
    # Lead with the wrist, gather the little finger first, briefly extend
    # the index to feel a surface, then redistribute the curl on release.
    reach=ease((frame-15)/39)-ease((frame-87)/49)
    press=ease((frame-51)/15)-ease((frame-74)/20)
    key('Hand.R',2-6*reach-4*press,3*reach,-2+5*reach)
    for i,n in enumerate(('Index','Middle','Ring','Little')):
        fold=ease((frame-31+4*i)/38)-ease((frame-80-4*i)/38)
        key(n+'.Metacarpal.R',-i*i*.58*fold,1.2*i*fold,(i-1.5)*.85*fold)
        if not i:vals=(7-9*reach+5*press,6-10*reach+7*press,4-5*reach+2*press)
        else:vals=(6+i*2+(6+i*2)*fold,7+i*2+(10+i*3)*fold,4+i+(6+i*2)*fold)
        for k,angle in enumerate(vals):
            key(f'{n}.0{k+1}.R',-angle,0,((i-1.5)*1.3*fold if k==0 else 0))
    key('Thumb.01.R',-3-1.25*reach,1.5*reach,-2.0*reach)
    key('Thumb.02.R',-5-2.5*press)
    key('Thumb.03.R',-3-5*reach)
rig.animation_data.action.name='Vey | test the water | right hand'
for frame,name in [(1,'Settle'),(50,'Reach'),(68,'Touch'),(101,'Withdraw'),(145,'Rest')]:
    sc.timeline_markers.new(name,frame=frame)
def aim(ob,point):
    ob.rotation_euler=(point-ob.location).to_track_quat('-Z','Y').to_euler()
centre=Vector((-.003,.062,-.015))
bpy.ops.object.camera_add(location=(-.105,-.135,.72))
cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.277
aim(cam,centre)
cam.rotation_euler=(cam.rotation_euler.to_quaternion() @ Quaternion((0,0,1),1.27)).to_euler()
for xyz,e,sz,col in [((-.23,.12,.32),1.32,.23,(1.,.84,.66)),((.18,-.18,.19),.46,.29,(.57,.78,1.)),((.21,.24,.08),1.35,.15,(1.,.73,.45))]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    l=bpy.context.object;l.data.energy=e;l.data.color=col;l.data.shape='DISK';l.data.size=sz;aim(l,centre)
stats={'correspondence':bones,'frames':{}}
for frame in (1,50,68,101,145):
    sc.frame_set(frame)
    deps=bpy.context.evaluated_depsgraph_get()
    ob=mesh.evaluated_get(deps)
    pts=[ob.matrix_world@v.co for v in ob.data.vertices]
    assert all(math.isfinite(c) for v in pts for c in v)
    stats['frames'][frame]=[list((rig.matrix_world@pb[n+'.03.R'].head)) for n in ('Index','Middle','Ring','Little','Thumb')]
assert stats['frames'][1]==stats['frames'][145]
(dest/'Spring.json').write_text(json.dumps(stats,indent=2))
sc.frame_set(68)
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Spring.blend'),compress=True)
for frame,label in [(1,'Rest'),(68,'Touch')]:
    sc.frame_set(frame)
    sc.render.filepath=str(output/('SpringR_'+label+'.png'))
    bpy.ops.render.render(write_still=True)

