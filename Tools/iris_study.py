"""Render the saved Blender dialogue rig at gameplay blink and open-eye frames."""
import bpy
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for ed,blink in [('Brine',29),('Marl',35)]:
    folder=root/'Previews/Iris'/ed
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Dialogue.blend'),load_ui=False)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.render.use_sequencer=False
    sc.render.use_compositing=False
    sc.cycles.samples=8
    sc.cycles.use_denoising=True
    sc.render.resolution_x=960
    sc.render.resolution_y=430
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.world=bpy.data.worlds.new('Court daylight')
    sc.world.color=(.39,.35,.32)
    target=Vector((0,-7,165.46))
    cam=sc.camera
    cam.location=(-6,-63,165.46)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=13.65
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    for o in list(sc.objects):
        if o.type=='LIGHT':o.hide_render=True
    for pos,energy,size,rgb in [((-23,-43,190),25500,26,(1,.88,.77)),((30,-36,168),11700,23,(.84,.92,1.))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        source=bpy.context.object
        light=source.data
        light.energy=energy
        light.shape='DISK'
        light.size=size
        light.color=rgb
        source.rotation_euler=(target-source.location).to_track_quat('-Z','Y').to_euler()
    mesh=sc.objects['SK_Rigger_Blend'].data
    assert mesh.has_custom_normals
    assert all(n.image.packed_file for n in mesh.materials['Head'].node_tree.nodes if n.type=='TEX_IMAGE')
    for name,frame in [('Open',1),('Shut',blink)]:
        sc.frame_set(frame)
        value=mesh.shape_keys.key_blocks['LidL'].value
        assert (value>.9)==(name=='Shut')
        sc.render.filepath=str(folder/('Blender'+name+'.png'))
        bpy.ops.render.render(write_still=True)
        print('ORBIT_PASS',ed,name,frame,value,flush=True)
