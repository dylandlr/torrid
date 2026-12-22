"""Matched Blender captures of the rebuilt heron beside the fal source, same cameras and lights.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/heron_capture.py [-- --turntable]
Writes Previews/Heron/Source_*.png from Art/Figures/Heron.glb and Previews/Heron/Rebuilt_*.png plus a
flight frame from Art/Heron/Heron.blend. With --turntable, 72 frames to Previews/Heron/Turntable/ and
Turntable.mp4 through the project ffmpeg.
"""
import bpy,math,sys,subprocess
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];OUT=R/'Previews/Heron';OUT.mkdir(parents=True,exist_ok=True)
CAMS=[('Front',(0,-2.3,.25),(0,0,0)),('Side',(2.3,0,.2),(0,0,0)),('Quarter',(1.5,-1.7,.9),(0,0,0)),('Head',(.5,-.55,.45),(0,-.03,.22))]
def stage(scale):
    s=bpy.context.scene
    s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=True
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in prefs.devices):s.cycles.device='GPU'
    except Exception:pass
    s.render.resolution_x=1280;s.render.resolution_y=960;s.render.film_transparent=False
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('W');s.world.use_nodes=True
    bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.42,.44,.47,1);bg.inputs[1].default_value=.9
    def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
    def light(n,loc,size,power,rgb):
        l=bpy.data.lights.new(n,'AREA');l.energy=power*scale*scale;l.color=rgb;l.shape='DISK';l.size=size*scale
        o=bpy.data.objects.new(n,l);s.collection.objects.link(o);o.location=Vector(loc)*scale;aim(o,(0,0,0))
    light('Key',(-1.2,-1.6,2.0),1.2,900,(1,.93,.82));light('Fill',(1.6,-1.4,.9),1.6,350,(.72,.84,1));light('Rim',(.6,1.6,1.6),.8,700,(1,.86,.65))
    cam=bpy.data.cameras.new('C');cam.lens=60;co=bpy.data.objects.new('C',cam);s.collection.objects.link(co);s.camera=co
    return s,co,aim
def shoot(prefix,scale,centre=(0,0,0)):
    s,co,aim=stage(scale)
    for name,loc,target in CAMS:
        co.location=Vector(loc)*scale+Vector(centre);aim(co,Vector(target)*scale+Vector(centre))
        s.render.filepath=str(OUT/(prefix+'_'+name+'.png'));bpy.ops.render.render(write_still=True)
    return s,co,aim
# Source: fal shell in metres, centred.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(R/'Art/Figures/Heron.glb'))
shoot('Source',1.)
# Rebuilt: scene in cm. The wingspan fills the same frame, so cameras scale by 100 about the body.
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Heron/Heron.blend'),load_ui=False)
rig=bpy.data.objects['Armature']
rig.animation_data.action=bpy.data.actions['A_Heron_Flap'];bpy.context.scene.frame_set(10)
s,co,aim=shoot('Rebuilt',100.,(0,0,62))
rig.animation_data.action=bpy.data.actions['A_Heron_Perch'];s.frame_set(1)
for name,loc,target in CAMS[:3]:
    co.location=Vector(loc)*100+Vector((0,0,45));aim(co,Vector(target)*100+Vector((0,0,45)))
    s.render.filepath=str(OUT/('Perch_'+name+'.png'));bpy.ops.render.render(write_still=True)
if '--turntable' in sys.argv:
    rig.animation_data.action=bpy.data.actions['A_Heron_Flap']
    folder=OUT/'Turntable';folder.mkdir(exist_ok=True)
    s.render.resolution_x=960;s.render.resolution_y=720;s.cycles.samples=24
    for f in range(72):
        a=math.radians(f*5);s.frame_set(1+f%36)
        co.location=Vector((math.sin(a)*200,-math.cos(a)*200,62+70));aim(co,(0,0,62))
        s.render.filepath=str(folder/('%03d.png'%f));bpy.ops.render.render(write_still=True)
    ffmpeg=next(iter(sorted((R/'.deps/imageio_ffmpeg/binaries').glob('ffmpeg*.exe'))))
    subprocess.run([str(ffmpeg),'-y','-loglevel','error','-framerate','24','-i',str(folder/'%03d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','20',str(OUT/'Turntable.mp4')],check=True)
print('HERON_CAPTURE_OK')
