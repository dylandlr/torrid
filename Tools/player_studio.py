from pathlib import Path
import bpy,math
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
import os,re
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
out=R/'Previews'/edition;out.mkdir(exist_ok=True)
def shoot():
    bpy.ops.wm.open_mainfile(filepath=str(D/'Rigger.blend'))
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


    s.render.resolution_x=560;s.render.resolution_y=820
    cm.ortho_scale=202
    shots=[('Stand',1,17),('Walk',4,72),('Walk',17,-25),('Sprint',7,-86),('Sprint',19,145),('Stand',1,0)]
    if s.objects.get('SK_Rigger_Base'):
        shots.extend([('Stand',16,18),('Stand',20,-80),('Stand',18,23),('BodyReach',22,50),
                      ('BodyExamine',44,-43),('Walk',33,65),('Sprint',11,-114),('Stand',36,-12)])
    for i,(mode,f,yaw) in enumerate(shots):
        if i>=6:
            for o in s.objects:
                if o.type!='MESH':continue
                group=o.name.removeprefix('SK_Rigger_')
                o.hide_render=(group not in ('Base','Gloves')) if i in (6,7,11) else group in ('Base','Hood')
        cm.ortho_scale=202
        rig.animation_data.action=bpy.data.actions['A_Rigger_'+mode]
        s.frame_set(f)
        target=Vector((0,0,91))
        a=math.radians(yaw)
        cam.location=target+Vector((math.sin(a)*380,-math.cos(a)*380,28))
        if i==5:
            target=Vector((0,-2,143));cm.ortho_scale=91
            cam.location=target+Vector((112,-382,32))
        if i in (8,9,10,13):
            target=Vector((0,-6,146 if i==8 else 139))
            if i==13:target=Vector((0,-2,160))
            cm.ortho_scale=52 if i==13 else (79 if i==8 else 112)
            cam.location=target+Vector((math.sin(a)*380,-math.cos(a)*380,20))
        aim(cam,target)
        s.render.filepath=str(out/f'Fit{i}.png')
        bpy.ops.render.render(write_still=True)
shoot()
