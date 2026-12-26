"""Run import_tessera.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
from unittest.mock import MagicMock
import hashlib,json,os,runpy,shutil,sys,tempfile,types

R=Path(__file__).resolve().parents[1]
DEST='/Game/Workshop/Tessera';PATINA='/Game/Workshop/Player/Patina/Shared'
STEMS={'Leather':'Grain','Brass':'Alloy','Braid':'Braid','Piping':'Weft','Cistern':'Cistern','Pointer':'Alloy'}
SURFACES=[DEST+'/M_Tessera_'+t for t in STEMS]
TEXTURES=sorted({(DEST if s in ('Braid','Cistern') else PATINA)+'/'+s+k for s in STEMS.values() for k in ('Base','Normal','Masks')})

class Thing:
    """An asset or struct with editor properties and metadata."""
    def __init__(self,path='',**props):self.path=path;self.props=props;self.tags={}
    def get_editor_property(self,key):return self.props.get(key)
    def set_editor_property(self,key,value):self.props[key]=value
    def copy(self):return Thing(**self.props)
    def get_name(self):return self.path.split('/')[-1]
    def get_path_name(self):return self.path+'.'+self.get_name()
class SkeletalMesh(Thing):pass
class Material(Thing):pass
class Texture2D(Thing):
    def blueprint_get_size_x(self):return 4096
    blueprint_get_size_y=blueprint_get_size_x

def project(*paths):
    """Editor content holding the hands and the named sleeve assets."""
    assets={'/Game/Workshop/FirstPerson/SK_Hands':SkeletalMesh(skeleton='bones')}
    for p in paths:
        stem=p.split('/')[-1]
        if stem.startswith('M_'):assets[p]=Material(p)
        elif stem.startswith('SK_'):assets[p]=mesh(p)
        else:
            kind=next(k for k in ('Base','Normal','Masks') if stem.endswith(k))
            assets[p]=Texture2D(p,compression_settings=kind,srgb=kind=='Base',flip_green_channel=False)
    return assets

def mesh(path):
    slots=[Thing(material_slot_name='M_Tessera_'+t) for t in STEMS]
    for slot,surface in zip(slots,SURFACES):slot.props['material_interface']=Material(surface)
    keys=[Thing('Pace%02d'%i) for i in range(13) if i!=6]
    return SkeletalMesh(path,skeleton='bones',morph_targets=keys,materials=slots)

def stand_in(script,assets,palm,command='',made=mesh,extend=None):
    """Run an importer once. Returns what happened and the error that stopped it, if any.

    made builds the asset that an import creates, and extend(ue,materials,did) adds what one importer alone needs.
    """
    did=dict(imported=[],autosaved=[],saved=[],built=[],log=[])
    ue=MagicMock()
    ue.SkeletalMesh,ue.Material,ue.Texture2D=SkeletalMesh,Material,Texture2D
    ue.SystemLibrary.get_command_line.return_value=command
    ue.FbxImportUI=lambda:Thing(skeletal_mesh_import_data=Thing())
    ue.AssetImportTask=Thing
    ue.log=did['log'].append
    for key,value in dict(BC7='Base',NORMALMAP='Normal',MASKS='Masks').items():setattr(ue.TextureCompressionSettings,'TC_'+key,value)
    editor=ue.get_editor_subsystem.return_value
    settings=Thing();editor.get_lod_build_settings.return_value=settings
    if command:settings.props=dict(use_full_precision_u_vs=True,use_high_precision_tangent_basis=True,recompute_normals=False,recompute_tangents=False)
    ue.SkeletalMeshComponent.return_value.get_num_bones.return_value=51

    ed=MagicMock()
    ed.does_asset_exist.side_effect=lambda p:p in assets
    ed.load_asset.side_effect=assets.get
    ed.set_metadata_tag.side_effect=lambda a,k,v:a.tags.__setitem__(k,v)
    ed.get_metadata_tag.side_effect=lambda a,k:a.tags.get(k,'')
    def tasks(jobs):
        for job in jobs:
            p=job.props['destination_path']+'/'+job.props['destination_name']
            assets[p]=made(p);job.get_objects=lambda:[assets[p]]
            if job.props['save']:did['autosaved'].append(p)
            did['imported'].append((p,Path(job.props['filename']).parent.name+'/'+Path(job.props['filename']).name))
    def props(obj,**values):
        for k,v in values.items():obj.set_editor_property(k,v)
        return obj
    materials=types.ModuleType('materials')
    materials.ED=ed;materials.GRAPH=MagicMock();materials.MP=MagicMock();materials.TC=ue.TextureCompressionSettings
    materials.TOOLS=MagicMock();materials.TOOLS.import_asset_tasks.side_effect=tasks
    materials.props=props;materials.save=lambda a:did['saved'].append(a.path);materials.wire=MagicMock()
    materials.texture=lambda *a:did['built'].append(a)
    def build(label):
        did['built'].append(label)
        m=MagicMock();m.asset=assets[DEST+'/'+label]=Material(DEST+'/'+label)
        return m
    materials.Material=build
    materials.GRAPH.recompile_material.return_value=[]
    materials.GRAPH.get_material_used_textures.side_effect=lambda surface:[assets[
        (DEST if s in ('Braid','Cistern') else PATINA)+'/'+s+k] for s in [STEMS[surface.get_name()[10:]]] for k in ('Base','Normal','Masks')]

    if extend:extend(ue,materials,did)
    kept={k:sys.modules.get(k) for k in ('unreal','materials')};path=list(sys.path);env=os.environ.get('TORRID_PALM')
    sys.modules.update(unreal=ue,materials=materials);os.environ['TORRID_PALM']=palm
    error=None
    try:runpy.run_path(str(script))
    except (AssertionError,RuntimeError,ValueError,OSError) as e:error=e
    finally:
        sys.path[:]=path
        for k,v in kept.items():
            if v is None:del sys.modules[k]
            else:sys.modules[k]=v
        if env is None:del os.environ['TORRID_PALM']
        else:os.environ['TORRID_PALM']=env
    return did,error

def run(assets,palm,verify=False):return stand_in(SCRIPT,assets,palm,'-CheckTessera' if verify else '')

def source(folder,name,data):
    folder.mkdir(parents=True,exist_ok=True)
    (folder/(name+'.fbx')).write_bytes(data)
    (folder/'Gauge.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest())))

if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_tessera.py';art=temp/'Art/Tessera'
        SCRIPT.parent.mkdir();shutil.copy(R/'Tools/import_tessera.py',SCRIPT)
        source(art,'SK_Tessera',b'old sleeve');source(art/'Thenar','SK_TesseraThenar',b'new sleeve')
        for s in STEMS.values():                         # Nacre reads the tiles it would build from
            if s in ('Braid','Cistern'):
                for k in ('Base','Normal','Masks'):(art/(s+k+'.png')).write_bytes(b'tile')
        (art/'Tiles.json').write_text(json.dumps({s+k+'.png':hashlib.sha256(b'tile').hexdigest() for s in ('Braid','Cistern') for k in ('Base','Normal','Masks')}))
        sleeve='/ThenarHands/Sleeve/SK_TesseraThenar';ready=[DEST+'/SK_Tessera',*SURFACES,*TEXTURES]

        content=project(*ready)
        did,error=run(content,'Thenar')
        assert not error,error
        assert did['imported']==[(sleeve,'Thenar/SK_TesseraThenar.fbx')],did['imported']
        assert not did['built'] and not did['autosaved'] and set(did['saved'])=={sleeve},did
        assert [s.get_editor_property('material_interface') for s in content[sleeve].get_editor_property('materials')]==[content[p] for p in SURFACES]
        assert any(line.startswith('TESSERA_OK') for line in did['log'])
        print('first import makes SK_TesseraThenar and saves nothing else')

        strays=project(*ready);strays[sleeve]=content[DEST+'/SK_Tessera'];strays[sleeve].tags=dict(content[sleeve].tags)
        did,error=run(strays,'Thenar')
        assert isinstance(error,RuntimeError) and 'Refused to save' in str(error) and not did['saved'],(error,did)
        content[DEST+'/SK_Tessera'].tags={}
        print('a /Game asset is never saved')

        for verify in (False,True):
            did,error=run(content,'Thenar',verify)
            assert not error and not did['imported'] and not did['built'],(error,did)
            assert set(did['saved'])==(set() if verify else {sleeve}),did
        print('the same FBX passes, in import and verify')

        source(art/'Thenar','SK_TesseraThenar',b'rebuilt sleeve')
        stale=project(*ready,sleeve)                     # an asset that carries no hash at all
        for assets in (content,stale):
            for verify in (False,True):
                did,error=run(assets,'Thenar',verify)
                assert isinstance(error,RuntimeError) and 'different FBX' in str(error),error
                assert not did['imported'] and not did['saved'] and not did['built'],did
        print('an asset from another FBX stops, in import and verify')

        for gone in (SURFACES[2],TEXTURES[0]):
            for verify in (False,True):
                assets=project(*[p for p in ready if p!=gone],*([sleeve] if verify else []))
                did,error=run(assets,'Thenar',verify)
                assert isinstance(error,RuntimeError) and 'Missing' in str(error) and gone in str(error),error
                assert not did['imported'] and not did['saved'] and not did['built'],did
        print('missing materials or textures stop before anything is made')

        content=project(DEST+'/SK_Tessera',*TEXTURES)
        did,error=run(content,'Nacre')
        assert not error,error
        assert not did['imported'] and did['built']==[p.split('/')[-1] for p in SURFACES],did
        assert did['saved']==[*SURFACES,DEST+'/SK_Tessera'] and not content[DEST+'/SK_Tessera'].tags,did
        print('Nacre still reuses SK_Tessera and builds its materials')
    print('PASS')
