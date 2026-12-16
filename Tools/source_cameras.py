"""Re-render each original paid GLB in Blender from the Unreal review camera.
Use authored mesh and materials as-is. No exported FBX, UE textures or edits.
"""
import bpy,sys,json,re,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exhibit_exchange as ex
out=ex.ROOT/'Previews/Surfaces/Blender'
out.mkdir(parents=True,exist_ok=True)
log=(ex.LOGS/'SurfaceAfter.log').read_text(errors='replace')
cams=re.findall(r'TORRID REVIEW (\w+) range ([0-9.]+) fov ([0-9.]+)',log)
assert len(cams)==12
rows={o['code']:o for o in json.loads((ex.ART/'Native/Index.json').read_text())}
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=12;s.cycles.max_bounces=4;s.cycles.use_denoising=True
s.render.threads_mode='FIXED';s.render.threads=3
cp=bpy.context.preferences.addons['cycles'].preferences
cp.compute_device_type='OPTIX';cp.get_devices()
if any(d.type=='OPTIX' for d in cp.devices):
    for d in cp.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
s.render.resolution_x=1600;s.render.resolution_y=900;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.world=bpy.data.worlds.new('Slate')
s.world.color=(.135,.16,.18)
def light(p,w,power,color):
    bpy.ops.object.light_add(type='AREA',location=p)
    l=bpy.context.object
    l.rotation_euler=(-l.location).to_track_quat('-Z','Y').to_euler()
    l.data.shape='DISK';l.data.size=w;l.data.energy=power;l.data.color=color
light((2.1,-2.6,3.2),2.5,280,(1.,.87,.73))
light((-2.1,-1.7,.85),3.,118,(.7,.84,1.))
light((.7,1.5,2.8),1.45,260,(1.,.92,.8))
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
for code,rng,fov in cams:
    path=ex.ART/rows[code]['source']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==rows[code]['original']
    objects,_,_,_=ex.load_item(code)
    assert len(objects)==1
    obj=objects[0]
    obj.matrix_world=Matrix(ex.matrix(ex.ITEMS[code][2])).to_4x4()@obj.matrix_world
    bpy.context.view_layer.update()
    m=np.array(obj.matrix_world)
    v=ex.coords(obj.data)@m[:3,:3].T+m[:3,3]
    span=v.max(0)-v.min(0)
    fit=ex.fit_fraction(code,span[[1,0,2]])
    if code=='S05':fit=sorted(d/c for d,c in zip(span[[1,0,2]],rows[code]['cm']))[1]
    size=max(rows[code]['cm'])
    obj.matrix_world=Matrix.Scale(1/(size*fit),4)@Matrix.Translation(-Vector((v.max(0)+v.min(0))*.5))@obj.matrix_world
    turn,elev={'S04':(-.7,.72),'S05':(.62,.38),'S02':(-.07,.17)}.get(code,(-.18,.17))
    cam.location=Vector((turn,-1,elev)).normalized()*float(rng)/size
    cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.angle=math.radians(float(fov))
    s.render.filepath=str(out/(code+'.png'))
    bpy.ops.render.render(write_still=True)
    print('SOURCE',code,flush=True)
    bpy.data.objects.remove(obj,do_unlink=True)

