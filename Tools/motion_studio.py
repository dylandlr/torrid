"""Photograph real rig poses. No postprocessing or projected billboard."""
import os,bpy,math,sys,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=R/'Art/Motion'
edition=os.environ.get('TORRID_TAKE','')
if edition:D=D/'Editions'/edition
cfg=json.loads((D/'Choreography.json').read_text(encoding='utf-8-sig'))
def photo(n):
    bpy.ops.wm.open_mainfile(filepath=str(D/(n+'_Performance.blend')))
    rig=bpy.data.objects['Armature']
    s=bpy.context.scene
    s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for dev in prefs.devices:dev.use=dev.type=='OPTIX'
        if any(dev.use for dev in prefs.devices):s.cycles.device='GPU'
    except Exception:pass
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('Cistern');s.world.use_nodes=True
    s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.14,.17,.205,1.)
    s.world.node_tree.nodes.get('Background').inputs[1].default_value=.51
    def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
    def light(label,loc,w,power,rgb):
        m=bpy.data.lights.new(label,'AREA')
        m.energy=power;m.color=rgb;m.shape='DISK';m.size=w
        obj=bpy.data.objects.new(label,m);s.collection.objects.link(obj)
        obj.location=loc;aim(obj,(0.,0.,152.))
    light('Window',(-93,-108,241),105,555000,(1.,.92,.81))
    light('Sky',(122,-121,174),110,298000,(.68,.84,1.))
    light('Rim',(56,68,212),56,715000,(1.,.83,.62))
    light('Floor',(-14,-158,76),102,105000,(1.,.90,.84))
    cm=bpy.data.cameras.new('Glass');cm.type='ORTHO';cm.clip_start=.2;cm.clip_end=2000
    cam=bpy.data.objects.new('Glass',cm);s.collection.objects.link(cam);s.camera=cam

    import numpy as np
    dest=R/'Previews/Motion'
    if edition:dest=dest/'Editions'/edition
    dest.mkdir(exist_ok=True,parents=True)
    entries=json.loads((D/'Takes.json').read_text())
    H=rig.data.bones['pelvis'].head_local.z*2
    mesh=bpy.data.objects.get(n+'_Boots') or next(o for o in s.objects if o.type=='MESH' and o.find_armature()==rig)
    for k,e in entries.items():
        if e['actor']!=n or (os.getenv('WALK_PROOF') and k!=os.getenv('WALK_PROOF')):continue
        rig.animation_data.action=bpy.data.actions['EX_'+k]
        speaking=e['kind']=='say'
        poses=[.05,.25,.5,.74] if not speaking else [.1,.31,.63,.78]
        if e['kind'] in ('walk','hurry','survey'):
            poses=[0,.07,.15,.24,.35,.45,.54,.62,.7,.78,.86,.94]
            floors=[]
            for frame in range(0,e['frames']+1,2):
                s.frame_set(frame+1)
                obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
                v=np.empty(3*len(obj.data.vertices),'f');obj.data.vertices.foreach_get('co',v)
                floors.append(float(v[2::3].min()))
            print('SOLE',k,min(floors),max(floors),flush=True)
        s.render.resolution_x=480;s.render.resolution_y=480 if speaking else 668
        cm.ortho_scale=46 if speaking else H*1.12
        a=math.radians(12 if speaking else 69 if e['kind']!='indicate' else 29)
        inspect=os.getenv('LAYERS') and n in cfg.get('layered',[]) and k==n+'_walk'
        if inspect:
            poses=[.54]*4
            a=math.radians(23)
            s.render.resolution_x=720;s.render.resolution_y=1002;s.cycles.samples=14
        for j,ph in enumerate(poses):
            if inspect:
                for idx,key in enumerate(['Jacket','Belt','Silk']):
                    bpy.data.objects[n+'_'+key].hide_render=j<=idx
            if os.getenv("FIT_PROOF"):a=math.radians([0,36,92,140,180,210,265,310,330,15,50,73][j])
            s.frame_set(1+round(e['frames']*ph))
            target=Vector((0,-3,H-18 if speaking else H*.5))
            cam.location=target+Vector((math.sin(a)*380,-math.cos(a)*380,9))
            aim(cam,target);s.render.filepath=str(dest/(('Layer' if inspect else k)+'_'+str(j)+'.png'))
            bpy.ops.render.render(write_still=True)
for n in cfg['actors']:photo(n)
