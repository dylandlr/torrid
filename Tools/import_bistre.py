"""Import the Bistre head (Brine's Ochre head through the hair pipeline) on the body skeleton.

Run via Tools/ImportBistre.ps1. Materials come from the imported Ochre head except the iris: M_Bistre_Iris
reads the scene exposure through the EyeAdaptation node so the pupil widens in the dark and closes in sun.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import unreal as ue
import os
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
ROOT='/Game/Workshop/Player/'
D=mat.ART/'Player/Bistre'
USAGE=(ue.MaterialUsage.MATUSAGE_SKELETAL_MESH,ue.MaterialUsage.MATUSAGE_MORPH_TARGETS)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
def hashfile(p):
    import hashlib;return hashlib.sha256(p.read_bytes()).hexdigest()
def fbx(name,path,bind,replace=False):
    target=dest+'/'+name
    if ED.does_asset_exist(target) and not replace:return read(target,ue.SkeletalMesh)
    opt=ue.FbxImportUI()
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=True,import_animations=False,
          create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,skeleton=bind,
          mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH)
    props(opt.get_editor_property('skeletal_mesh_import_data'),vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=True,
          normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=dest,destination_name=name,factory=ue.FbxFactory(),automated=True,replace_existing=replace,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    return read(target,ue.SkeletalMesh)
def pupil_iris(ed,base_iris):
    """Iris with an exposure-driven pupil. The painted pupil is 35 % of the iris diameter; the mask
    grows it to 55 % when the eye adaptation says the scene is dark and shrinks it to 25 % in sun."""
    m=mat.Material('M_Bistre_Iris')
    tex=m.node('TextureSample',-1100,-440,texture=read('/Game/Workshop/Player/Weave/Iris',ue.Texture2D) if ED.does_asset_exist('/Game/Workshop/Player/Weave/Iris') else [t for t in GRAPH.get_material_used_textures(base_iris) if 'Iris' in t.get_name()][0])
    uv=m.node('TextureCoordinate',-1700,120,coordinate_index=0)
    centred=m.binary('Subtract',-1450,120,uv,m.node('Constant2Vector',-1700,260,r=.5,g=.5))
    dot=m.binary('DotProduct',-1200,120,centred,centred)
    radius2=m.node('SquareRoot',-1000,120);wire(dot,radius2)
    # Exposure: EyeAdaptation returns the current exposure scale; log2 maps dark scenes high, bright low.
    exposure=m.node('EyeAdaptation',-1700,520)
    lg=m.node('Logarithm2',-1450,520);wire(exposure,lg)
    dark=m.node('Saturate',-1000,520);wire(m.binary('Multiply',-1200,520,m.binary('Add',-1300,600,lg,2.),.16),dark)
    pupil=m.node('LinearInterpolate',-780,420);props(pupil,const_a=.125,const_b=.275);wire(dark,pupil,'Alpha')
    edge=m.binary('Subtract',-560,300,radius2,pupil)
    mask=m.node('Saturate',-380,300);wire(m.binary('Multiply',-470,300,edge,28.),mask)
    dark_col=m.rgb(-560,-100,(.006,.004,.003))
    colour=m.node('LinearInterpolate',-200,-300);wire(dark_col,colour,'A');wire(tex,colour,'B');wire(mask,colour,'Alpha')
    m.outputs[MP.MP_BASE_COLOR]=colour
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-200,0,r=.34)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-200,140,r=.22)
    for usage in USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
    m.commit()
    return m.asset
for ed in [e for e in ('Brine','Marl') if (D/e/'SK_Rigger_Bistre.fbx').exists()]:
    mat.DEST=dest=ROOT+ed
    owner=read(dest+'/SK_Rigger_Legs_Skeleton',ue.Skeleton)
    base=read(dest+'/SK_Rigger_Ochre',ue.SkeletalMesh)
    palette={str(s.get_editor_property('material_slot_name')).split('.')[0]:s.get_editor_property('material_interface') for s in base.get_editor_property('materials')}
    assert all(palette.values())
    palette['Iris']=pupil_iris(ed,palette['Iris'])
    folder=D/ed
    meta=json.loads((folder/'Sculpt.json').read_text())
    file=folder/'SK_Rigger_Bistre.fbx'
    assert hashfile(file)==meta['sha256']
    receipt=folder/'Import.json'
    # TORRID_BISTRE_REIMPORT=Brine[,Marl] replaces the head in place (references such as the groom binding survive).
    again=ed in os.getenv('TORRID_BISTRE_REIMPORT','').split(',')
    if ED.does_asset_exist(dest+'/SK_Rigger_Bistre') and receipt.exists() and not again:
        assert json.loads(receipt.read_text())['Bistre']['sha256']==meta['sha256'],'changed Bistre source needs a fresh namespace (or TORRID_BISTRE_REIMPORT)'
    obj=fbx('SK_Rigger_Bistre',file,owner,replace=again)
    assert obj.get_editor_property('skeleton')==owner
    slots=obj.get_editor_property('materials');names=[]
    for j,slot in enumerate(slots):
        tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
        val=slot.copy();props(val,material_interface=palette[tag]);slots[j]=val;names.append(tag)
    assert set(names)==set(meta['slots']),names
    props(obj,materials=slots);save(obj)
    shapes=sorted(i.get_name() for i in obj.get_editor_property('morph_targets'))
    assert len(shapes)==38 and shapes==sorted(meta['shapes']),len(shapes)
    receipt.write_text(json.dumps({'Bistre':dict(sha256=meta['sha256'],shapes=shapes,slots=names,materials={k:palette[k].get_name() for k in names})},indent=2))
    ue.log('BISTRE_READY '+ed+' '+str(len(shapes)))
ue.log('BISTRE_OK')
