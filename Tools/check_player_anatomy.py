"""Run against a Rigger.blend in background to check the body beneath work clothes."""
import bpy,sys,math,os,json
import numpy as np
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'Tools'))
from player_anatomy import build
out=R/'Previews'/'Anatomy';out.mkdir(exist_ok=True)
s=bpy.context.scene
rig=bpy.data.objects['Armature']
hands=bpy.data.objects['SK_Rigger_Gloves']
twill=bpy.data.materials['Twill']
for ob in s.objects:
    if ob.type=='MESH' and ob!=hands:ob.hide_render=True;ob.hide_set(True)
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    if any(dev.use for dev in prefs.devices):s.cycles.device='GPU'
except Exception:pass
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Cistern');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.14,.17,.205,1.)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.51
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(label,loc,w,power,rgb):
    m=bpy.data.lights.new(label,'AREA');m.energy=power;m.color=rgb;m.shape='DISK';m.size=w
    obj=bpy.data.objects.new(label,m);s.collection.objects.link(obj);obj.location=loc;aim(obj,(0.,0.,138.))
light('Window',(-93,-108,241),105,555000,(1.,.92,.81))
light('Sky',(122,-121,174),110,298000,(.68,.84,1.))
light('Rim',(56,68,212),56,715000,(1.,.83,.62))
light('Floor',(-14,-158,76),102,105000,(1.,.90,.84))
cm=bpy.data.cameras.new('Glass');cm.type='ORTHO';cm.clip_start=.2;cm.clip_end=2000
cam=bpy.data.objects.new('Glass',cm);s.collection.objects.link(cam);s.camera=cam
report={}
for mode in ('male','female'):
    o=build(rig,[hands],{'anatomy':mode},twill)
    assert all(1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<1.e-4 for v in o.data.vertices)
    print('BASE_OK',mode,len(o.data.vertices),flush=True)
    info=report[mode]={'vertices':len(o.data.vertices),'bounds':{}}
    for label,clip,f,yaw,height,size in [('Fit','Stand',1,18,90,195),('Head','Stand',1,19,165,36),('Stride','Walk',5,-52,91,196)]:
        rig.animation_data.action=bpy.data.actions['A_Rigger_'+clip]
        s.frame_set(f)
        v=np.zeros(len(o.data.vertices)*3,'f')
        o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get('co',v)
        v=v.reshape(-1,3)
        assert np.isfinite(v).all()
        info['bounds'][label]=[v.min(0).tolist(),v.max(0).tolist()]
        cm.ortho_scale=size;s.render.resolution_x,s.render.resolution_y=(520,600) if label=='Head' else (450,760)
        a=math.radians(yaw);target=Vector((0,0,height))
        cam.location=target+Vector((math.sin(a)*380,-math.cos(a)*380,9));aim(cam,target)
        s.render.filepath=str(out/(mode+label+'.png'))
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o,do_unlink=True)
(out/'Anatomy.json').write_text(json.dumps(report,indent=2))
print('ANATOMY_OK',flush=True)

