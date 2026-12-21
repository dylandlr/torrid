"""Load the Warden FBX kit without image search. Require every URI to resolve within this kit."""
import bpy,sys,json
from pathlib import Path
ed=Path(sys.argv[-1]).resolve()
mounts=json.loads((ed/'Modules/Mounts.json').read_text())['groups']
out={}
srcs=sorted((ed/'FBX').glob('*.fbx'))+sorted((ed/'Modules').glob('*.fbx'))+[ed/'Takes/A_Signal.fbx']
assert len(srcs)==18
for f in srcs:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result=bpy.ops.import_scene.fbx(filepath=str(f),use_image_search=False,use_anim=True,ignore_leaf_bones=False)
    assert 'FINISHED' in result
    arms=list(bpy.data.armatures)
    assert len(arms)==1 and len(arms[0].bones)==61,(f.name,len(arms),len(arms[0].bones) if arms else None)
    meshes=list(bpy.data.meshes)
    maps=set()
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath:
            p=Path(bpy.path.abspath(im.filepath)).resolve()
            assert p.is_file() and p.is_relative_to(ed/'4K'),(f.name,im.name,str(p))
            assert tuple(im.size)==(4096,4096)
            maps.add(p.name)
    tris=0
    for mesh in meshes:
        mesh.calc_loop_triangles()
        tris+=len(mesh.loop_triangles)
    if f.stem.startswith('SK_'):
        assert len(meshes)==1 and len(maps) in (2,4),(f.name,len(meshes),maps)
        assert tris==(435326 if f.stem=='SK_Warden' else mounts[f.stem]['triangles'])
    else:
        assert not meshes and len(bpy.data.actions)>0 and not maps,(f.name,len(bpy.data.actions))
    out[f.relative_to(ed).as_posix()]=dict(bones=61,triangles=tris,maps=sorted(maps),actions=len(bpy.data.actions))
    print('BK06_FBX',f.name,tris,len(maps),len(bpy.data.actions),flush=True)
(ed.parent/'read_fbx.json').write_text(json.dumps(out,indent=2)+'\n')
print('BK06_FBX_ALL',len(out))
