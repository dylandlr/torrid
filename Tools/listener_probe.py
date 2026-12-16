from pathlib import Path
import bpy, math, numpy as np
from mathutils import Vector
D=Path(__file__).resolve().parents[1]/'Art/Listener'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(D/'Listener.glb'))
S=bpy.context.scene
mesh=[o for o in S.objects if o.type=='MESH']
for o in mesh:
    o.data.transform(o.matrix_world)
    o.matrix_world.identity()
    print(o.name,len(o.data.vertices),len(o.data.polygons),o.dimensions[:])
    v=np.array([x.co[:] for x in o.data.vertices])
    print(v.min(axis=0),v.max(axis=0))
    for f in (.015,.07,.14,.24,.33,.45):
        z=v[:,2].min()+f*np.ptp(v[:,2])
        p=v[np.abs(v[:,2]-z)<.008]
        if len(p)>1:
            print('z',z,np.round(np.quantile(p,[.01,.5,.99],axis=0),3))
for i in bpy.data.images:print(i.name,i.size[:])
S.render.engine='CYCLES'
S.cycles.samples=3
S.cycles.use_denoising=True
S.render.resolution_x=720;S.render.resolution_y=720;S.render.resolution_percentage=100
S.world=bpy.data.worlds.new('warm');S.world.color=(.55,.53,.5)
def attach(data):
    ob=bpy.data.objects.new(data.name,data);S.collection.objects.link(ob);return ob
cam=attach(bpy.data.cameras.new('Bench'));cam.data.type='ORTHO';cam.data.ortho_scale=max(np.ptp(v,axis=0))*1.45;S.camera=cam
cen=Vector((v.min(axis=0)+v.max(axis=0))*.5)
for offset in [(1,-2,3),(-2,2,1)]:
    ob=attach(bpy.data.lights.new('Strip','AREA'));ob.data.energy=105;ob.data.size=2
    ob.location=cen+Vector(offset);ob.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
for name,offset in [('Plan',(0,0,3)),('Elevation',(0,-3,0)),('Under',(2,-3,-2))]:
    cam.location=cen+Vector(offset)
    cam.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
    S.render.filepath=str(D.parents[1]/'Saved/Studio/frames/Blender'/('Listener'+name+'.png'))
    bpy.ops.render.render(write_still=True)
