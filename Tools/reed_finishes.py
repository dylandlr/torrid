"""Read the authored Principled surfaces. Preserve per-scene variation and linear RGB."""
import bpy, json
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'Art/Reeds'
data={}
for scene in ['Keepers','Houses','Tools']:
    bpy.ops.wm.open_mainfile(filepath=str(out/('Houses_V2.blend' if scene=='Houses' else scene+'.blend')),load_ui=False)
    data[scene]={}
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH': continue
        for m in obj.data.materials:
            if not m or not m.use_nodes: continue
            b=m.node_tree.nodes.get('Principled BSDF')
            if b is None: continue
            p=b.inputs
            d=dict(color=list(p['Base Color'].default_value)[:3],metal=p['Metallic'].default_value,
                   rough=p['Roughness'].default_value,emission=p['Emission Strength'].default_value,
                   light=list(p['Emission Color'].default_value)[:3])
            if p['Base Color'].is_linked:
                tint=p['Base Color'].links[0].from_node
                assert tint.blend_type=='MULTIPLY'
                curve=tint.inputs[2].links[0].from_node
                tex=curve.inputs[0].links[0].from_node.inputs[0].links[0].from_node
                d.update(color=list(tint.inputs[1].default_value)[:3],texture=Path(bpy.path.abspath(tex.image.filepath)).stem,
                         remap=[v.default_value for v in curve.inputs[1:5]])
            data[scene][m.name]=d
    print(scene, list(data[scene]))
    assert len(data[scene])==(13 if scene=='Tools' else 16)
(out/'Finishes.json').write_text(json.dumps(data,indent=2))

