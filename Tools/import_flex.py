"""Bring the hands with joints that keep their shape into the ThenarHands plugin as SK_ThenarFlex.

The mesh gets a skeleton of its own: it may carry 28 helper bones, which have no business on the hands' shared one. It wears the material of
SK_Thenar, which stays as the leader. The material may get the usage flag for morph targets, or the corrective shapes would not
be drawn; nothing else of the plain hand changes. It saves nothing in /Game, and refuses to stand in for an asset
made from another FBX. -CheckFlex opens the finished asset and checks it without saving.

The folds of a closed fist are in the mesh's own fist shape. With Creases.png beside the FBX, how deep in a fold each point of the skin
then lies, the mesh wears a copy of that material whose skin is darker and redder in there, M_ThenarFolds. FlexHand.inl fades them in, each hand by its own fist. Taking the picture
away and importing again goes back to the plain material.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save as keep
src=Path(__file__).resolve().parents[1]/'Art/Rill/ThenarFlex'
SHAPES={f'{n}_{s}' for s in 'RL' for n in ['fist']+[f'roll_{d}_0{j}' for d in('thumb','index','middle','ring','pinky') for j in(2,3)]}
# Shapes that move nothing in the hand without helpers, which keeps the plain thumb. Unreal drops them. flex_fit.py lists them as
# 'empty' in Fit.json; a Fit.json from before that has these four.
THUMB={f'roll_thumb_0{j}_{s}' for s in 'RL' for j in(2,3)}
out='/ThenarHands/Flex';name='SK_ThenarFlex';target=out+'/'+name;BONES=(51,79)   # without and with the helpers
hand='/ThenarHands/Hand/SK_Thenar';picture=src/'Creases.png';relief=out+'/Creases';creased=out+'/M_ThenarFolds'
verify='-checkflex' in ue.SystemLibrary.get_command_line().lower()
ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands'],True)
def read(path):
    mesh=ED.load_asset(path)
    if not isinstance(mesh,ue.SkeletalMesh):raise ValueError((path,mesh))
    return mesh
def save(asset):
    if not asset.get_path_name().startswith('/ThenarHands/'):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
def worn(mesh):
    return {str(s.get_editor_property('material_slot_name')):s.get_editor_property('material_interface') for s in mesh.get_editor_property('materials')}
if not ED.does_asset_exist(hand):raise RuntimeError('Import this first: '+hand)
palm=list(worn(read(hand)).values())
if len(palm)!=1 or not palm[0]:raise RuntimeError((hand,'should wear one material',palm))
shared=read(hand).get_editor_property('skeleton');morph=ue.MaterialUsage.MATUSAGE_MORPH_TARGETS
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
keys=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
path=src/(name+'.fbx')
DEEP=(.42,.10,.07)   # what is left of the skin's own colour at the bottom of a fold: skin pressed together is red, and little light gets in
def folds(plain):
    """The plain skin, darker and redder in the folds of a fist. Both hands share their texture, so each needs a share of its own."""
    stamp=hashlib.sha256(picture.read_bytes()).hexdigest()
    for made in(relief,creased):
        if ED.does_asset_exist(made) and ED.get_metadata_tag(ED.load_asset(made),'TorridPng')!=stamp:
            raise RuntimeError(made+' was made from a different picture. Delete '+relief+' and '+creased+' and import again.')
    if ED.does_asset_exist(creased):return ED.load_asset(creased)
    mat.ART=src;mat.DEST=out
    t=mat.texture(picture.name,TC.TC_MASKS);props(t,srgb=False);ED.set_metadata_tag(t,'TorridPng',stamp);save(t)
    skin=ED.duplicate_asset(plain.get_path_name().split('.')[0],creased)
    if not isinstance(skin,ue.Material):raise RuntimeError('Cannot copy the skin to '+creased)
    under=GRAPH.get_material_property_input_node(skin,MP.MP_BASE_COLOR);pin=GRAPH.get_material_property_input_node_output_name(skin,MP.MP_BASE_COLOR)
    if not under:raise RuntimeError('The skin has no colour of its own to darken in the folds')
    def node(kind,x,y,inputs={},**values):
        n=GRAPH.create_material_expression(skin,getattr(ue,'MaterialExpression'+kind),x,y)
        if n is None:raise RuntimeError('Cannot create '+kind)
        props(n,**values)
        for pin,source in inputs.items():wire(source,n,pin)
        return n
    # Which hand this is: the side of the plane between the hands where the skin lies at rest. FlexHand.inl gives the way across.
    side=node('Saturate',-1500,1300,{'':node('DotProduct',-1700,1300,{'A':node('PreSkinnedPosition',-1950,1250),'B':node('VectorParameter',-1950,1350,parameter_name='FoldAxis',default_value=ue.LinearColor(1.,0.,0.,0.))})})
    left,right,depth=(node('ScalarParameter',-1700,1500+90*i,parameter_name=n,default_value=v) for i,(n,v) in enumerate((('FoldLeft',0.),('FoldRight',0.),('FoldDepth',1.))))
    share=node('Multiply',-1100,1400,{'A':node('LinearInterpolate',-1300,1400,{'A':left,'B':right,'Alpha':side}),'B':depth})
    share=node('VertexInterpolator',-900,1400,{'':share})
    fold=node('ComponentMask',-1200,900,{'':node('TextureSample',-1500,900,texture=t,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_MASKS)},r=True,g=False,b=False,a=False)
    kept=node('LinearInterpolate',-600,900,{'A':node('Constant3Vector',-850,800,constant=ue.LinearColor(1.,1.,1.,1.)),'B':node('Constant3Vector',-850,900,constant=ue.LinearColor(*DEEP,1.)),
        'Alpha':node('Saturate',-750,1100,{'':node('Multiply',-900,1100,{'A':fold,'B':share})})})
    done=node('Multiply',-300,900,{'B':kept});wire(under,done,'A',pin)
    # SkinTint turns the whole skin's colour, the light that comes through it too. It is white until the game says otherwise: -SkinBlue in FlexHand.inl.
    tint=node('VectorParameter',-600,1300,parameter_name='SkinTint',default_value=ue.LinearColor(1.,1.,1.,1.))
    def through(source,out,prop,y):
        end=node('Multiply',-100,y,{'B':tint});wire(source,end,'A',out)
        if not GRAPH.connect_material_property(end,'',prop) or GRAPH.get_material_property_input_node(skin,prop)!=end:raise RuntimeError('Cannot wire the skin colour')
    glow=GRAPH.get_material_property_input_node(skin,MP.MP_SUBSURFACE_COLOR);way=GRAPH.get_material_property_input_node_output_name(skin,MP.MP_SUBSURFACE_COLOR)
    through(done,'',MP.MP_BASE_COLOR,900)
    if glow:through(glow,way,MP.MP_SUBSURFACE_COLOR,1100)
    props(skin,two_sided=False)                       # the last change after the graph, so that the editor takes in the new parameters
    ED.set_metadata_tag(skin,'TorridPng',stamp);save(skin)
    return skin
# The check can run where the FBX is gone. Where it is there, the asset has to be made from it.
if verify and path.exists() and ED.get_metadata_tag(read(target),'TorridFbx')!=hashlib.sha256(path.read_bytes()).hexdigest():
    raise RuntimeError(target+' was made from a different FBX.')
if not verify:
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==json.loads((src/'Fit.json').read_text())['fbx'],'The FBX is not the one the fit reported'
    if not GRAPH.has_material_usage(palm[0],morph):GRAPH.set_base_material_usage(palm[0],morph,True);save(palm[0])
    if not ED.does_directory_exist(out) and not ED.make_directory(out):raise RuntimeError('The ThenarHands plugin is not mounted')
    fresh=not ED.does_asset_exist(target)
    if not fresh:
        mesh=read(target)
        if ED.get_metadata_tag(read(target),'TorridFbx')!=digest:
            raise RuntimeError(target+' was made from a different FBX. Delete that asset and its skeleton and import again.')
    else:
        opt=ue.FbxImportUI()
        # No skeleton given: the importer makes SK_ThenarFlex_Skeleton beside the mesh.
        props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
            create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
            mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH)
        props(opt.get_editor_property('skeletal_mesh_import_data'),import_morph_targets=True,
            normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
            convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
        TOOLS.import_asset_tasks([props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=out,destination_name=name,
            factory=ue.FbxFactory(),automated=True,replace_existing=False,save=False,options=opt)])
        mesh=read(target)
        cfg=editor.get_lod_build_settings(mesh,0);props(cfg,**keys);editor.set_lod_build_settings(mesh,0,cfg)
        ED.set_metadata_tag(mesh,'TorridFbx',digest)
    surface=folds(palm[0]) if picture.exists() else palm[0]
    if fresh or list(worn(mesh).values())!=[surface]:
        made=mesh.get_editor_property('materials')
        for i,s in enumerate(made):made[i]=props(s.copy(),material_interface=surface)
        props(mesh,materials=made)
        save(mesh.get_editor_property('skeleton'));save(mesh)
mesh=read(target);skeleton=mesh.get_editor_property('skeleton')
assert skeleton and skeleton!=shared,'This mesh must stay off the shared skeleton'
assert skeleton.get_path_name().startswith('/ThenarHands/Flex/'),skeleton.get_path_name()
cfg=editor.get_lod_build_settings(mesh,0)
for k,v in keys.items():assert cfg.get_editor_property(k)==v,k
skin=list(worn(mesh).values());folded=skin!=palm
if folded or picture.exists():
    assert ED.does_asset_exist(creased) and skin==[ED.load_asset(creased)],worn(mesh)
    # The check can run where the picture is gone, too.
    if picture.exists():
        for made in(relief,creased):assert ED.get_metadata_tag(ED.load_asset(made),'TorridPng')==hashlib.sha256(picture.read_bytes()).hexdigest(),made+' was made from a different picture'
    t=ED.load_asset(relief);assert t.get_editor_property('compression_settings')==TC.TC_MASKS and not t.get_editor_property('srgb')
    if verify:
        assert not GRAPH.recompile_material(skin[0]),'The folds do not compile'
        assert t in list(GRAPH.get_material_used_textures(skin[0])),'The folds are not in the skin'
assert GRAPH.has_material_usage(skin[0],morph) and GRAPH.has_material_usage(skin[0],ue.MaterialUsage.MATUSAGE_SKELETAL_MESH),'The skin must be allowed on skeletal meshes with morph targets'
part=ue.SkeletalMeshComponent();part.set_skinned_asset_and_update(mesh)
fit=src/'Fit.json';fit=json.loads(fit.read_text()) if fit.exists() else {};bones=(fit['bones'],) if fit else BONES
assert set(bones)<=set(BONES) and part.get_num_bones() in bones,(part.get_num_bones(),bones)
have=[str(n) for n in mesh.get_all_morph_target_names()]
empty=set(fit.get('empty',THUMB if part.get_num_bones()==51 else ()))
assert empty<=THUMB,('Only the thumb may go without its shapes: the game needs the rest',sorted(empty))
missing=sorted(q for q in SHAPES-empty if not any(n.endswith(q) for n in have))
assert not missing,('Corrective shapes did not arrive',missing)
ue.log('FLEX_OK %s, %d corrective shapes%s'%(target,len(have),', skin folds' if folded else ''))
