"""Run against a fitted .blend to install the same packed map consumed by Unreal."""
from pathlib import Path
import bpy

blend=Path(bpy.data.filepath)
name=blend.stem
assert name in ('WatchHelm','WardenHero')
mat=bpy.data.materials['M_'+name+'_0']
shader=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
split=shader.inputs['Metallic'].links[0].from_node
texture=next(socket.links[0].from_node for socket in split.inputs if socket.is_linked)
assert texture.type=='TEX_IMAGE'
new=bpy.data.images.load(str(blend.parent/('T_'+name+'_0_EnamelMR.png')),check_existing=True)
new.colorspace_settings.name='Non-Color'
texture.image=new
new.pack()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
print('WARDEN_ENAMEL',name,new.size[:])
