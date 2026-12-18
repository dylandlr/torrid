"""Add reduction LODs to the two fitted street rigs the Old Chimes vendors wear.

LOD0 is untouched. LOD1 keeps about 35% of the triangles and LOD2 about 12%,
with the head and hands weighted to survive. Screen sizes put a vendor behind
a counter on LOD1 from about 6 m and on LOD2 from about 15 m at 1280 x 720.
Repeatable: run through Tools/VendorLods.ps1. Writes Art/Vendors/lods.json, and
Art/Vendors/derived.json with each rewritten mesh's hash and the hash it started
from, so Tools/restore_runtime.py can tell the LOD pass from a local edit.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,TOOLS,props,save
GAIT='/Game/Workshop/Motion/Editions/Gait'
MESHES=['SK_EX_Sef','SK_EX_Sef_Boots','SK_EX_Sef_Breeches','SK_EX_Sef_Jacket','SK_EX_Sef_Belt','SK_EX_Sef_Silk','SK_EX_Mara']
# Derived vendor heads, when imported (Tools/import_vendor_heads.py).
_heads=mat.ART/'Vendors/imported.json'
if _heads.exists():MESHES+=sorted(json.loads(_heads.read_text()))
LEVELS=[(1.,1.),(.35,.26),(.12,.10)]
KEEP=['head','neck','jaw','eye_L','eye_R','hand_L','hand_R','Head','Neck','Hand_L','Hand_R']
SUB=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
out=mat.ART/'Vendors'
out.mkdir(exist_ok=True)
record={}
CONTENT=mat.ART.parent/'Content'
def package(name):
    return (CONTENT/GAIT[len('/Game/'):]/(name+'.uasset')).relative_to(mat.ART.parent).as_posix()
def digest(rel):
    f=mat.ART.parent/rel
    return hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
verify='-VerifyLods' in sys.argv or ue.SystemLibrary.parse_param(ue.SystemLibrary.get_command_line(),'VerifyLods')
def settings_asset():
    path=GAIT+'/LS_Vendors'
    if ED.does_asset_exist(path):return ED.load_asset(path)
    factory=ue.DataAssetFactory()
    props(factory,data_asset_class=ue.SkeletalMeshLODSettings)
    return TOOLS.create_asset('LS_Vendors',GAIT,ue.SkeletalMeshLODSettings,factory)
def group(keep,screen):
    g=ue.SkeletalMeshLODGroupSettings()
    r=ue.SkeletalMeshOptimizationSettings()
    props(r,termination_criterion=ue.SkeletalMeshTerminationCriterion.SMTC_NUM_OF_TRIANGLES,
          num_of_triangles_percentage=keep,num_of_vert_percentage=keep,
          enforce_bone_boundaries=False,lock_edges=False,lock_color_bounaries=False,recalc_normals=True,
          remap_morph_targets=True,max_num_of_triangles=0,max_num_of_verts=0)
    props(g,reduction_settings=r,lod_hysteresis=.02,
          bones_to_prioritize=[ue.Name(k) for k in KEEP],weight_of_prioritization=.9)
    ss=ue.PerPlatformFloat();props(ss,default=screen)
    props(g,screen_size=ss)
    return g
# Only the packages this pass saves (the meshes and LS_Vendors) can be recorded as derived.
before_files={rel:digest(rel) for rel in map(package,MESHES+['LS_Vendors'])}
after_files=dict(before_files)
_chain=out/'derived.json'
prior=json.loads(_chain.read_text(encoding='utf-8')) if _chain.exists() else {}
def write_chain(saved):
    # Keep each file's first source hash across repeated passes, so the chain ends at the released file.
    # Rewritten after every save, so a pass that fails part way still leaves its saved meshes traceable.
    after_files[package(saved)]=digest(package(saved))
    chain={}
    for rel,source in before_files.items():
        now=after_files[rel]
        if source is None or now is None:continue
        if rel in prior and prior[rel]['sha256']==source:source=prior[rel]['source']
        if source!=now:chain[rel]=dict(source=source,sha256=now)
    _chain.write_text(json.dumps(chain,indent=2),encoding='utf-8')
lods=settings_asset()
props(lods,lod_groups=[group(k,s) for k,s in LEVELS])
save(lods)
write_chain('LS_Vendors')
for name in MESHES:
    path=GAIT+'/'+name
    mesh=ED.load_asset(path)
    assert isinstance(mesh,ue.SkeletalMesh),path
    before=SUB.get_lod_count(mesh)
    verts0=SUB.get_num_verts(mesh,0)
    if not verify:
        # Assigning the settings asset applies its groups; new LOD entries copy them on creation.
        props(mesh,lod_settings=lods)
        if not SUB.regenerate_lod(mesh,new_lod_count=len(LEVELS),regenerate_even_if_imported=True,generate_base_lod=False):
            raise RuntimeError('LOD generation failed for '+name)
        save(mesh)
        write_chain(name)
    count=SUB.get_lod_count(mesh)
    verts=[SUB.get_num_verts(mesh,i) for i in range(count)]
    assert count==len(LEVELS) and SUB.get_num_verts(mesh,0)==verts0,(name,count,verts0,verts)
    record[name]=dict(lodsBefore=before,lods=count,verts=verts,screen=[s for _,s in LEVELS],keep=[k for k,_ in LEVELS])
    ue.log('VENDOR_LOD %s lods %d verts %s'%(name,count,verts))
(out/'lods.json').write_text(json.dumps(record,indent=2))
ue.log('VENDOR_LODS_OK')
