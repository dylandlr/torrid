"""Check skeletal bind transforms against each body from the FBXs sent to UE."""
from pathlib import Path
import bpy,numpy as np,json
R=Path(__file__).resolve().parents[1]
def inspect(src):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,colors_type='SRGB')
    rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    actor,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert actor.parent==rig
    bind={b.name:np.asarray(rig.matrix_world@b.matrix_local) for b in rig.data.bones}
    assert len(bind)==64
    if src.stem=='SK_Rigger_Loom':
        keys=actor.data.shape_keys.key_blocks
        assert len(keys)==39
        point=lambda:np.empty((len(actor.data.vertices),3),'f')
        base=point();temp=point()
        keys[0].data.foreach_get('co',base.ravel())
        assert np.isfinite(base).all()
        for key in list(keys)[1:]:
            key.data.foreach_get('co',temp.ravel())
            assert np.isfinite(temp).all() and np.max(abs(temp-base))<5.,key.name
        assert all(v.groups and abs(sum(g.weight for g in v.groups)-1)<.002 for v in actor.data.vertices)
    return bind
for ed in ['Brine','Marl']:
    d=R/'Art/Player/Loom'/ed
    ref=inspect(R/'Art/Player'/ed/'SK_Rigger_Legs.fbx')
    result={}
    for name in ['SK_Rigger_Loom','SK_Rigger_LoomCoat','SK_Fiber']:
        data=inspect(d/(name+'.fbx'))
        assert set(ref)==set(data)
        result[name]=max(float(np.abs(data[k]-ref[k]).max()) for k in ref)
        print('BIND',ed,name,result[name],flush=True)
        assert result[name]<.0005
    (d/'Bind.json').write_text(json.dumps(result,indent=2))

