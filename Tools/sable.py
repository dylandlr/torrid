"""Export the moveable periocular assembly on each original player rig."""
from pathlib import Path
import sys,bpy,hashlib,json
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
import kohl_lashes,kohl_stage,bmesh,math
from mathutils import Vector,Matrix
S=R/'Art/Player/Sable'
def gaze(mesh,ed):
 # Rotate each original shape about the globe center, without translation
 # or flattening the iris. Lay out ocular UVs before changing the aim.
 bm=bmesh.new();bm.from_mesh(mesh)
 uv=bm.loops.layers.uv.active
 layers=list(bm.verts.layers.shape.values())
 man=ed=='Brine'
 ex,z,front,r=(2.908,165.53,-8.06,1.235) if man else (3.156,165.25,-9.83,1.30)
 pitch=Matrix.Rotation(.046 if man else .055,3,'X')
 shell=[f for f in bm.faces if f.material_index==3]
 for f in shell:
    for l in f.loops:
        p=l.vert.co
        l[uv].uv=(.5+(abs(p.x)-ex)/3.36,.5+(p.z-z)/3.36)
 for v in {v for f in bm.faces if f.material_index in [2,3,4] for v in f.verts}:
    c=Vector((math.copysign(ex,v.co.x),front+r,z))
    # Ease the change away from the lens, holding the extended corners still.
    angle=max(0.,min(1.,(front+.80-v.co.y)/.53))
    angle=angle**2*(3-2*angle)
    for k in layers:
        local=v[k]-c
        v[k]=v[k].lerp(c+pitch@local,angle)
    v.co=v[bm.verts.layers.shape['Basis']]
 bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
 mesh.color_attributes.active_color=mesh.color_attributes['Base']
def sclera(mat):
 mat.use_nodes=True
 tree=mat.node_tree
 t=tree.nodes.new('ShaderNodeTexImage')
 t.image=bpy.data.images.load(str(S/'VeilBase.png'),check_existing=True)
 t.image.filepath=bpy.path.relpath(str(S/'VeilBase.png'))
 t.location=(-350,310)
 bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
 tree.links.new(t.outputs[0],bs.inputs['Base Color'])
 bs.inputs['Roughness'].default_value=.31
 bs.inputs['Specular IOR Level'].default_value=.18
def run(ed):
 d=R/'Art/Player/Kohl'/ed
 bpy.ops.wm.open_mainfile(filepath=str(d/'Fold.blend'),load_ui=False)
 face=bpy.data.objects['SK_Rigger_Kohl'];rig=face.parent;mesh=face.data
 d=S/ed;d.mkdir(parents=True,exist_ok=True)
 gaze(mesh,ed)
 lash=kohl_lashes.install(face,rig,ed,fitted=True)
 beard={}
 if ed=='Brine':
    import kohl_beard
    beard=kohl_beard.install(face,rig,ed)
 face.name=mesh.name='SK_Rigger_Sable'
 keys=mesh.shape_keys.key_blocks
 assert len(keys)==39 and mesh.has_custom_normals
 for m in mesh.materials:
    if m.name=='Sclera':sclera(m)
    elif m.name not in ('Cornea','Lash','Meniscus','Whisker'):
        kohl_stage.set_surface(m,face,m.name,ed)
        if m.name=='Iris':
            m.node_tree.nodes['Iris pigment'].inputs[2].default_value=(.87,.75,.63,1) if ed=='Brine' else (.69,.43,.4,1)
 bpy.ops.object.select_all(action='DESELECT')
 for obj in (face,rig):obj.hide_set(False);obj.hide_render=False;obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Sable.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(beard=beard,lash=lash,sha256=hashlib.sha256((d/'SK_Rigger_Sable.fbx').read_bytes()).hexdigest(),vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
 (d/'Sculpt.json').write_text(json.dumps(report,indent=2))
 print('SCULPT',ed,report,flush=True)
for ed in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):run(ed)
