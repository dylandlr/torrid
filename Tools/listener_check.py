"""Check the exported GLB's actual sole positions after a clean reimport."""
from pathlib import Path
from mathutils import Vector
import bpy,numpy as np,json,math
D=Path(__file__).resolve().parents[1]/'Art/Listener'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(D/'Tripod.glb'))
S=bpy.context.scene
rig,=[o for o in S.objects if o.type=='ARMATURE']
model,=[o for o in S.objects if o.type=='MESH' and len(o.data.polygons)>100000]
assert len(rig.data.bones)==19 and len(model.data.polygons)==150000
assert sum(1 for im in bpy.data.images if list(im.size)==[2048,2048])>=3
print('walk',rig.animation_data.action.frame_range[:],S.render.fps,flush=True)
def verts():
    ob=model.evaluated_get(bpy.context.evaluated_depsgraph_get())
    arr=np.empty((len(ob.data.vertices),3),np.float32)
    ob.data.vertices.foreach_get('co',arr.ravel())
    return arr@np.array(ob.matrix_world.to_3x3()).T+np.array(ob.matrix_world.translation)
S.render.fps=30
S.frame_set(1)
rest=verts()
feet=[]
for i,y in enumerate((-1,0,1)):
    for j,x in enumerate((-1,1)):
        label=('Fore','Waist','Hind')[i]+('.R' if j else '.L')
        group=model.vertex_groups['Shoe.'+label].index
        ids=[v.index for v in model.data.vertices if any(g.group==group and g.weight>.9999 for g in v.groups)]
        z=rest[ids,2].min()
        pad=np.array(ids)[rest[ids,2]<z+.006]
        assert len(pad)>8
        feet.append((pad,(i+j)%2))
start,end=rig.animation_data.action.frame_range[:]
assert abs((end-start)-30)<.01
drift=[];lift=[]
for frame in range(31):
    S.frame_set(round(start)+frame)
    cur=verts()
    assert np.isfinite(cur).all()
    for pad,phase in feet:
        if (frame+15*phase)%30<=15 and frame and (frame+15*phase)%30>0:
            drift.append(np.linalg.norm(cur[pad]-prev[pad],axis=1).max())
        else:lift.append(cur[pad,2].min()-rest[pad,2].min())
    prev=cur
print('pads',len(drift),max(drift),max(lift),flush=True)
assert len(drift)==90 and max(drift)<.001 and max(lift)>.078
proof=dict(stance_intervals=len(drift),max_planted_vertex_delta_m=max(drift),swing_m=max(lift))
(D/'Reimport.json').write_text(json.dumps(proof,indent=2,default=float))
S.render.engine='CYCLES'
S.cycles.samples=5
S.cycles.use_denoising=True
S.render.resolution_x=720;S.render.resolution_y=720;S.render.resolution_percentage=100
S.world=bpy.data.worlds.new('warm');S.world.color=(.21,.22,.24)
def attach(data):
    ob=bpy.data.objects.new(data.name,data);S.collection.objects.link(ob);return ob
cam=attach(bpy.data.cameras.new('Bench'));cam.data.type='ORTHO';cam.data.ortho_scale=2.30;S.camera=cam
cen=Vector((rest.min(axis=0)+rest.max(axis=0))*.5)
for offset in [(1,-2,3),(-2,2,1)]:
    ob=attach(bpy.data.lights.new('Strip','AREA'));ob.data.energy=235;ob.data.size=2
    ob.location=cen+Vector(offset);ob.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()

bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,rest[:,2].min()-.001))
mat=bpy.data.materials.new('Salt');mat.diffuse_color=(.36,.29,.22,1)
bpy.context.object.data.materials.append(mat)
S.render.resolution_x=940;S.render.resolution_y=630
cam.data.ortho_scale=2.64
for i in range(30):
    S.frame_set(round(start)+i)
    cen.y=-.28*i/30
    offset=Vector((1.8,-3.,1.35))
    cam.location=cen+offset
    cam.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
    S.render.filepath=str(D.parents[1]/'Saved/Studio/frames/Blender'/f'ListenerSole{i:02}.png')
    bpy.ops.render.render(write_still=True)
