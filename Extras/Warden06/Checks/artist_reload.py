"""Reopen the three artist files and verify rig, geometry, UVs and image links."""
import bpy,sys,hashlib,json,math
import numpy as np
from pathlib import Path
from mathutils import Vector as V
root=Path(__file__).resolve().parents[1]
ed=root/'Edition'
proof=root/'Review'
def opened(f):
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=True,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    return bpy.context.scene
def verify():
    arm=bpy.data.objects['Armature']
    sc=bpy.context.scene
    sc.frame_set(sc.frame_current)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    h=hashlib.sha256()
    def put(at,k,d):
        xs=np.zeros(len(at)*d,dtype=np.float32)
        at.foreach_get(k,xs)
        h.update(xs.tobytes())
    for ob in sorted((ob for ob in sc.objects if ob.type=='MESH'),key=lambda ob:ob.name):
        h.update(ob.name.encode())
        put(ob.data.vertices,'co',3)
        put(ob.data.uv_layers.active.data,'uv',2)
        se=ob.evaluated_get(dg)
        put(se.data.vertices,'co',3)
    for m in ('Enamel','Works'):
        for node in bpy.data.materials[m].node_tree.nodes:
            if node.type=='TEX_IMAGE':
                im=node.image
                assert im.filepath.startswith('//')
                assert Path(bpy.path.abspath(im.filepath)).is_file()
    return dict(hash=h.hexdigest(),frame=sc.frame_current,bones=len(arm.data.bones),actions=sorted(a.name for a in bpy.data.actions),drivers=len(arm.animation_data.drivers) if arm.animation_data else 0)

ed=Path(sys.argv[-1]).resolve()
report={}
for file in ('Warden06.blend','Warden06_IK.blend','Takes/Warden06_Signal.blend'):
    sc=opened(ed/file);stats=verify()
    assert stats['bones']==(61 if file=='Warden06.blend' else 85),stats
    if stats['bones']>61:assert stats['drivers']==70,stats
    for m in ('Enamel','Works'):
        for node in bpy.data.materials[m].node_tree.nodes:
            if node.type=='TEX_IMAGE':
                p=Path(bpy.path.abspath(node.image.filepath)).resolve()
                assert p.is_relative_to(ed) and tuple(node.image.size)==(4096,4096)
    report[file]=stats
(ed.parent/'rebuilt.json').write_text(json.dumps(report,indent=2))
