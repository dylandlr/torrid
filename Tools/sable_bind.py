"""Check skeletal bind transforms against each body from the FBXs sent to UE."""
from pathlib import Path
import bpy,numpy as np,json,sys
revision='Ochre' if '--ochre' in sys.argv else 'Sienna' if '--sienna' in sys.argv else 'Patina' if '--patina' in sys.argv else 'Umber' if '--umber' in sys.argv else 'Flax' if '--flax' in sys.argv else 'Silk' if '--silk' in sys.argv else 'Enamel' if '--enamel' in sys.argv else 'Sable'
R=Path(__file__).resolve().parents[1]
def inspect(src):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,colors_type='SRGB')
    rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    actor,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert actor.parent==rig
    bind={b.name:np.asarray(rig.matrix_world@b.matrix_local) for b in rig.data.bones}
    assert len(bind)==64
    if src.stem in ('SK_Rigger_Sable','SK_Rigger_Enamel','SK_Rigger_Silk','SK_Rigger_Flax','SK_Rigger_Umber','SK_Rigger_Patina','SK_Rigger_Sienna','SK_Rigger_Ochre'):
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
    d=R/'Art/Player'/revision/ed
    ref=inspect(R/'Art/Player'/ed/'SK_Rigger_Legs.fbx')
    result={}
    parts=['SK_Rigger_'+revision]
    if revision=='Patina' and '--tailored' in sys.argv:
        parts+=['SK_Rigger_PatinaCoat','SK_Rigger_PatinaThread']
    if revision in ('Sienna','Ochre'):parts+=['SK_Rigger_SiennaCoat','SK_Rigger_PatinaThread']
    for name in parts:
        src=R/'Art/Player/Patina'/ed if name=='SK_Rigger_PatinaThread' else R/'Art/Player/Sienna'/ed if name=='SK_Rigger_SiennaCoat' else d
        data=inspect(src/(name+'.fbx'))
        assert set(ref)==set(data)
        result[name]=max(float(np.abs(data[k]-ref[k]).max()) for k in ref)
        print('BIND',ed,name,result[name],flush=True)
        assert result[name]<.0005
    (d/'Bind.json').write_text(json.dumps(result,indent=2))
