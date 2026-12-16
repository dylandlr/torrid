"""Reopen the two complete Blender performances and inspect their bindings and embedded speech."""
import bpy,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'Previews/Livery'
for ed in ('Brine','Marl'):
    bpy.ops.wm.open_mainfile(filepath=str(root/ed/'Performance.blend'),load_ui=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE' and 'pelvis' in o.data.bones)
    assert len(rig.data.bones)==64 and scene.render.fps==60
    assert scene.frame_start==1 and scene.frame_end==181
    assert rig.animation_data.action.name.startswith('A_Rigger_Signal')
    actor=scene.objects['SK_Rigger_Groom']
    assert len(actor.data.shape_keys.key_blocks)==39
    for name in ('Groom','Livery','Legs','Mantle','Gloves'):
        obj=scene.objects['SK_Rigger_'+name]
        assert not obj.hide_render
        assert any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers)
    assert scene.sequence_editor.strips['Fish Audio / '+ed].sound.packed_file
    for name in ('Groom','Livery'):
        for m in scene.objects['SK_Rigger_'+name].data.materials:
            for n in m.node_tree.nodes:
                if n.type=='TEX_IMAGE':assert n.image and n.image.packed_file,(ed,m.name,n.name)
    samples=[]
    for i in (1,15,23,43,65,86,115,155,181):
        scene.frame_set(i)
        samples.append((rig.pose.bones['hand_R' if ed=='Brine' else 'hand_L'].head.z,actor.data.shape_keys.key_blocks['Jaw'].value))
    assert max(s[0] for s in samples)>125 and max(s[1] for s in samples)>.25
    print('PERFORMANCE_OK',ed,flush=True)
