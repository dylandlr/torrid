"""Fit the new enamel to the existing Cycles rig and reopen it to check packed artwork."""
from pathlib import Path
import bpy,math,sys
from mathutils import Vector
r=Path(__file__).resolve().parents[1]
stage=r/'Saved/Studio'
src=stage/'AquiferStudy/Chase.blend'
out=r/'Art/Lathe/NineWellsAssembly.blend'
bpy.ops.wm.open_mainfile(filepath=str(src))
sc=bpy.context.scene
face,=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and abs(o.location.y+.337)<.0001 and abs(o.dimensions.x-.756)<.001]
mat=bpy.data.materials.new('Nine Wells | fired copper transfer')
mat.use_nodes=True
g=mat.node_tree;n=g.nodes.new;wire=g.links.new
bs=g.nodes['Principled BSDF']
bs.inputs['Metallic'].default_value=.12;bs.inputs['Roughness'].default_value=.325
pos=n('ShaderNodeNewGeometry');pos.location=(-1300,30)
split=n('ShaderNodeSeparateXYZ');split.location=(-1110,30);wire(pos.outputs['Position'],split.inputs[0])
pair=n('ShaderNodeCombineXYZ');pair.location=(-660,30)
for i,k in enumerate(['X','Z']):
    axis=n('ShaderNodeMath');axis.location=(-885,80-210*i);axis.operation='MULTIPLY_ADD'
    axis.inputs[1].default_value=(-1 if i==0 else 1)/.784;axis.inputs[2].default_value=.5
    wire(split.outputs[k],axis.inputs[0]);wire(axis.outputs[0],pair.inputs[i])
plate=n('ShaderNodeTexImage');plate.location=(-455,85)
plate.image=bpy.data.images.load(str(r/'Art/Lathe/T_NineWells.png'))
wire(pair.outputs[0],plate.inputs['Vector']);wire(plate.outputs[0],bs.inputs['Base Color'])
noise=n('ShaderNodeTexNoise');noise.location=(-715,-375)
noise.inputs['Scale'].default_value=164;noise.inputs['Detail'].default_value=4
wire(pos.outputs['Position'],noise.inputs['Vector'])
b=n('ShaderNodeBump');b.location=(-385,-348);b.inputs['Distance'].default_value=.0013;b.inputs['Strength'].default_value=.11
wire(noise.outputs['Fac'],b.inputs['Height']);wire(b.outputs[0],bs.inputs['Normal'])
face.data.materials[0]=mat
face.name='Nine Wells / inner register'
sc.render.threads_mode='FIXED';sc.render.threads=3
cam=sc.camera
for frame in (0,40,71):
    e=frame/71;e=e*e*(3-2*e)
    cam.location=(-.84+1.26*e,-3.05+2.16*e-.346,-.47+.016*math.sin(17*e))
    target=Vector((.23-.37*e,-.346,-.18+.11*e))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=frame+1)
    cam.keyframe_insert('rotation_euler',frame=frame+1)
    sc.frame_set(frame+1)
    sc.render.filepath=str(stage/f'frames/Blender/Wells_Final_{frame:02d}.png')
    bpy.ops.render.render(write_still=True)
sc.frame_start=1;sc.frame_end=72;sc.render.fps=24;sc.frame_set(41)
bpy.ops.file.pack_all()
assert not out.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out))
for name in ['T_NineWells.png','T_Dust_Oxide_B.png']:
    image=bpy.data.images[name]
    assert image.packed_file and tuple(image.size)==(2048,2048)
print('NINE WELLS ASSEMBLY OK')
