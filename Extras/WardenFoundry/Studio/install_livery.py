from pathlib import Path
import bpy

root=Path(__file__).resolve().parents[1]
folder=root/'Edition'/'Warden06'
mat=bpy.data.materials['M_Warden06_0']
shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
paint=shader.inputs['Base Color'].links[0].from_node
assert paint.type=='TEX_IMAGE'
paint.image=bpy.data.images.load(str(folder/'T_Warden06_0_Livery.png'),check_existing=True)
paint.image.colorspace_settings.name='sRGB'
paint.image.pack()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Warden06.blend'),compress=True)
