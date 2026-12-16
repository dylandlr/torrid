"""Oblique inspection of the actual fitted hero meshes, with the head in bind space."""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector
D=Path(__file__).resolve().parents[1]/'Previews'/('Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Umber' if '--umber' in sys.argv else 'Flax' if '--flax' in sys.argv else 'Silk' if '--silk' in sys.argv else 'Enamel')
for ed in ('Brine','Marl'):
    bpy.ops.wm.open_mainfile(filepath=str(D/ed/'Studio.blend'),load_ui=False)
    sc=bpy.context.scene
    face=sc.objects['SK_Rigger_'+D.name]
    face.parent.data.pose_position='REST'
    keys=face.data.shape_keys
    keys.animation_data_clear()
    for k in keys.key_blocks:k.value=0.
    sc.cycles.samples=6
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    sc.render.resolution_x=768
    sc.render.resolution_y=880
    sc.render.resolution_percentage=100
    sc.render.threads_mode='FIXED'
    sc.render.threads=2
    sc.render.image_settings.file_format='PNG'
    cam=sc.camera
    cam.parent=None
    cam.constraints.clear()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=31.5
    for angle,pose in [(-44,'Rest'),(36,'Reply')]:
        a=math.radians(angle)
        if pose=='Reply':
            for key,value in [('Jaw',.62),('Wide',.20),('BrowL',.18),('BrowR',.24),('CheekL',.23),('TongueTip',.27)]:
                keys.key_blocks[key].value=value
        for s in 'LR':keys.key_blocks['Lid'+s].value=.135
        at=Vector((0,-3,164.2))
        cam.location=at+Vector((94*math.sin(a),-94*math.cos(a),2))
        cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        sc.render.filepath=str(D/ed/('Angle'+pose+'.png'))
        bpy.ops.render.render(write_still=True)
