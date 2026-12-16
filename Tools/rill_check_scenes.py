"""Write just the hand scenes and actions, omitting workstation screens and file history."""
import bpy
from pathlib import Path
R=Path(__file__).resolve().parents[1]
out=R/'Saved/Publish/rill-1/Portable'
for name in ('Player/Brine/RiggerHands.blend','Rill/Ember/Hands.blend'):
    src=R/'Art'/name
    dst=out/'Art'/name
    bpy.ops.wm.open_mainfile(filepath=str(dst),use_scripts=False,load_ui=False)
    assert 'Armature' in bpy.context.scene.objects
    assert bpy.data.objects['Armature'] and bpy.data.objects['SK_Rigger_Cuffs']
    assert len(bpy.data.actions)>=6
    if name.startswith('Rill/'):
        assert len(bpy.data.objects['SK_Ember'].data.polygons)==112832
        assert all(n.image.packed_file for n in bpy.data.objects['SK_Ember'].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
    print('SCENE OK',name)
