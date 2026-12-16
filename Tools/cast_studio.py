"""Photograph real rig poses. No postprocessing or projected billboard."""
import bpy,math,sys,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parents[1]
D=R/'Art/Cast'
cfg=json.loads((D/'Roles.json').read_text(encoding='utf-8-sig'))
def photo(n):
    bpy.ops.wm.open_mainfile(filepath=str(D/n/(n+'.blend')))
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
    c=cfg[n]
    H=json.loads((D/n/'Bind.json').read_text())['height_cm']
    frames=[('Portrait',1,-4,49,H-19,1320),('Side',37,53,44,H-17,960),('Blink',round(60*c['blinks'][0])+1,8,35,H-15,720),('Body',47,19,H*1.09,H*.5,1100)]
    for mode,frame,angle,span,z,width in frames:
        s.frame_set(frame)
        cm.ortho_scale=span
        s.render.resolution_x=width;s.render.resolution_y=width
        a=math.radians(angle)
        p=Vector(((c['center']-300)/20.,-4.,z))
        cam.location=p+Vector((math.sin(a)*340,-math.cos(a)*340,13))
        aim(cam,p)
        s.render.filepath=str(R/'Previews/Cast'/(n+mode+'.png'))
        bpy.ops.render.render(write_still=True)
for n in sys.argv[sys.argv.index('--')+1:] or cfg:photo(n)
