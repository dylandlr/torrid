"""Compare camera-space inspection arcs on the fitted wrist with the original rig.

TORRID_PALM=Thenar inspects SK_Thenar with the sleeve in Art/Tessera/Thenar.
"""
import bpy,json,os,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[1];D=R/'Art/Tessera'
palm=os.environ.get('TORRID_PALM','Nacre')
assert palm in ('Nacre','Thenar')
if palm=='Thenar':D=D/'Thenar'
bpy.ops.wm.open_mainfile(filepath=str(D/'Tailor.blend'),load_ui=False,use_scripts=False)
rig=bpy.data.objects['Armature'];S=bpy.context.scene
obj=bpy.data.objects['SK_Tessera'];skin=bpy.data.objects['SK_'+palm]
def triangles(o):
    m=o.data;m.calc_loop_triangles()
    return [tuple(t.vertices) for t in m.loop_triangles]
cloth,dermis=triangles(obj),triangles(skin)
def positions(o):
    m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    arr=np.empty(3*len(m.vertices),dtype=np.float32);m.vertices.foreach_get('co',arr)
    return arr.reshape(-1,3).tolist()
def tree(verts,faces):return BVHTree.FromPolygons(verts,faces,all_triangles=True)
from mathutils import Vector,Matrix
import math
rig.animation_data.action=bpy.data.actions['A_Rigger_examine']
hand=rig.pose.bones['hand.L']
def smooth(t):
 t=max(0,min(t,1))
 return t*t*(3-2*t)
def angle(f):
 return smooth((f-95)/26)*smooth((157-f)/23)
def camera(f):
 t=(f-1)/60
 b=smooth((t-1.53)/.48)*smooth((2.9-t)/.56)
 turn=Matrix.Rotation(math.radians(27*b),3,'Z')@Matrix.Rotation(math.radians(38+22*b),3,'X')
 wrist=Vector((-7,31,-7))
 shift=Vector((2.7+.4*b,5-12-b,-1+.45-.45*b))+wrist-turn@wrist
 return turn,shift
clavicle=rig.pose.bones['clavicle.L']
rest=clavicle.matrix_basis.copy()
def correct(f,degree):
 clavicle.matrix_basis=rest
 for c in hand.constraints:c.mute=False
 rig.animation_data.action=bpy.data.actions['A_Rigger_examine']
 S.frame_set(f)
 turn,shift=camera(f)
 if degree:
    basis=[p.matrix_basis.copy() for p in rig.pose.bones]
    rig.animation_data.action=None
    for p,matrix in zip(rig.pose.bones,basis):p.matrix_basis=matrix
    M=hand.matrix.copy()
    for c in hand.constraints:c.mute=True
    bpy.context.view_layer.update()
    axis=turn.inverted()@Vector((1,0,0))
    rot=Matrix.Rotation(math.radians(degree*angle(f)),4,axis)
    # Drop the clavicle, elbow pole and IK control equally. Elbow and wrist
    # keep their relative positions. The game uses the post-IK parent pose.
    offset=turn.inverted()@Vector((0,0,-1.8*angle(f)))
    for name in ['clavicle.L','ik_wrist.L','pole_elbow.L']:
        bone=rig.pose.bones[name]
        pose=bone.matrix.copy()
        pose.translation+=offset
        bone.matrix=pose
    bpy.context.view_layer.update()
    assert (hand.head-M.translation-offset).length<.001
    N=rot@M;N.translation=M.translation+offset;hand.matrix=N
    bpy.context.view_layer.update()
    assert abs(hand.matrix.to_quaternion().dot(N.to_quaternion()))>.99999
 return turn,shift
root=R;hands=skin
for ob in S.objects:ob.hide_render=ob not in [rig,obj,skin]
m=hands.data
idx=np.array([l.vertex_index for l in m.loops]);uv=np.array([x.uv[:] for x in m.uv_layers[0].data])*[4096,-4096]+[0,4096]
zones=[]
for center in [(831,2525),(924,3296),(1451,3941),(2368,3902),(2961,3053)]:
 z=np.unique(idx[np.linalg.norm(uv-center,axis=1)<43]);z=z[[m.vertices[q].co.x<0 for q in z]];zones.append(z)

def attach(data):
    ob=bpy.data.objects.new(data.name,data);S.collection.objects.link(ob);return ob
cam=attach(bpy.data.cameras.new("Inspection"));cam.data.lens=48;S.camera=cam
S.render.engine='CYCLES';S.cycles.samples=5;S.cycles.use_denoising=True
S.render.resolution_x=1280;S.render.resolution_y=720;S.render.resolution_percentage=100
S.render.film_transparent=False
S.world=bpy.data.worlds.new('Blue gray');S.world.color=(.075,.09,.12)
S.render.image_settings.file_format='PNG';S.render.use_sequencer=False
S.view_settings.view_transform='AgX';S.view_settings.exposure=0
out=root/'Saved/Studio/frames/Blender'
out.mkdir(parents=True,exist_ok=True)
(R/'Saved/ImportReview').mkdir(parents=True,exist_ok=True)
def aim(obj,target,delta):
    obj.location=target+Vector(delta)
    obj.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
lights=[]
for i,(delta,w,size,color) in enumerate([((-22,-18,26),27000,22,(1,.82,.64)),((16,14,15),24000,12,(1,.62,.34)),((17,-20,9),13500,15,(.65,.79,1))]):
    ob=attach(bpy.data.lights.new(str(i),'AREA'));ob.data.energy=w;ob.data.size=size;ob.data.color=color
    lights.append((ob,delta))
cam.data.angle=math.radians(82)

def display(f,deg):
    turn,shift=correct(f,deg)

    pt=Vector((-5,32,-3))
    cam.location=turn.inverted()@(-shift)
    cam.rotation_euler=(turn.inverted()@Matrix.Rotation(math.pi/2,3,'X')).to_euler()
    for ob,delta in lights:aim(ob,pt,delta)
    S.render.filepath=str(out/f'Wrist{f}D{deg}.png')
    bpy.ops.render.render(write_still=True)
sys.path.insert(0,str(R/'.agents/skills/unreal-import-fidelity/scripts'))
from feature_view import feature_view
projection={}
def metrics(f,deg):
    turn,shift=correct(f,deg)
    deps=bpy.context.evaluated_depsgraph_get()
    m=skin.evaluated_get(deps).data
    patches=[]
    for z in zones:
        points=[(turn@m.vertices[q].co+shift)[:] for q in z]
        normals=[(turn@m.vertices[q].normal)[:] for q in z]
        patch=feature_view(points,normals,1280,720,82)
        weights={}
        for q in z:
            for g in skin.data.vertices[q].groups:
                name=skin.vertex_groups[g.group].name
                if name in rig.pose.bones:
                    weights[name]=weights.get(name,0)+g.weight
        patch['joint']=max(weights,key=weights.get)
        patches.append(patch)
    projection.setdefault(f,{})[deg]=patches
    return [p['facing'] for p in patches]
def sweep():
    adjacent=list(map(set,dermis))
    results={}
    for f in range(1,176):
        correct(f,30)
        mesh=tree(positions(skin),dermis)
        hits=sum(a<b and adjacent[a].isdisjoint(adjacent[b]) for a,b in mesh.overlap(mesh))
        sleeve=len(mesh.overlap(tree(positions(obj),cloth)))
        results[f]=[hits,sleeve]
        if f%20==0:print('WRIST',f,hits,sleeve,flush=True)
    print('PEAK',np.max(list(results.values()),axis=0),flush=True)
    assert not any(any(x) for x in results.values())
    return results
report={f:{d:metrics(f,d) for d in (0,23,30,36)} for f in (116,127,132,141)}
print('ANGLES',report,flush=True)
(R/'Saved/ImportReview/WristProjection.json').write_text(json.dumps(projection,indent=1))
if '--projection-only' not in sys.argv:
    for f in (127,116,141):
        for deg in ((0,23,30,36) if f==127 else (0,30)):display(f,deg)
    data=dict(nail_facing=report,checks=sweep())
    (R/'Saved/ImportReview/WristArc.json').write_text(json.dumps(data,indent=1))
