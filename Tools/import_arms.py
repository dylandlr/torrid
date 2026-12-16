"""Import the paired hand study into its own artist folder. Leaves the game untouched."""
import unreal as ue
from pathlib import Path
import sys,json,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,wire,save
mat.DEST=dest='/Game/Workshop/FirstPerson'
base=mat.ART/'FirstPerson'
data=json.loads((base/'Export.json').read_text(encoding='utf-8-sig'))
verify='-checkarms' in ue.SystemLibrary.get_command_line().lower()
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj

def fbx(name,path,bind=None):
    target=dest+'/'+name
    kind=ue.SkeletalMesh if bind is None else ue.AnimSequence
    if ED.does_asset_exist(target) or verify:return read(target,kind)
    opt=ue.FbxImportUI()
    skin=bind is None
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,
        import_mesh=skin,import_animations=not skin,create_physics_asset=False,
        import_materials=False,import_textures=False,override_full_name=True,
        mesh_type_to_import=(ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION))
    if skin:
        obj=opt.get_editor_property('skeletal_mesh_import_data')
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.REPLACE,import_morph_targets=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,
              convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    else:
        props(opt,skeleton=bind)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=60,remove_redundant_keys=False,
              import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    ue.log('TORRID_ARMS_LOAD '+name+' '+str([i.get_name() for i in job.get_objects()]))
    return read(target,kind)

mesh=fbx('SK_Hands',base/'Hands.fbx')
skeleton=mesh.get_editor_property('skeleton')
assert isinstance(skeleton,ue.Skeleton)
if not verify:save(skeleton)
assert skeleton.get_path_name().startswith(dest+'/')
ue.log('TORRID_ARMS_BIND '+skeleton.get_path_name())
component=ue.SkeletalMeshComponent()
component.set_skinned_asset_and_update(mesh)
bones=[str(component.get_bone_name(i)) for i in range(component.get_num_bones())]
ue.log('TORRID_ARMS_BONES '+str(bones))
assert len(bones)==data['bones'] and bones[0].lower()=='root'
def norm(x):return x.lower().replace('_','.').replace(' ','')
for side in ('L','R'):
    i=[norm(b) for b in bones].index('hand.'+side.lower())
    pos=component.get_ref_pose_position(i)
    ue.log('TORRID_ARMS_FOREARM '+side+' '+str(pos))
    assert abs(math.sqrt(pos.x**2+pos.y**2+pos.z**2)-data['forearm_cm'])<.04
slots=mesh.get_editor_property('materials')
names=[str(s.get_editor_property('material_slot_name')) for s in slots]
ue.log('TORRID_ARMS_SLOTS '+str(names))
assert sorted(names)==sorted(data['slots'])
for code,frames in data['clips'].items():
    anim=fbx('A_FP_'+code,base/'Clips'/(code+'.fbx'),skeleton)
    assert anim.get_editor_property('skeleton')==skeleton
    length=anim.get_play_length()
    ue.log('TORRID_ARM_CLIP '+code+' '+str(length))
    assert abs(length-(frames-1)/60)<.0005,(code,length,frames)
# Direct controls over ten material slots. Preview colour uses baked vertex
# variation. Woven cloth, pearwood and enamel read their 1K PBR maps at UV0.
mapids=dict(Selvedge='Selvedge',Scion='Scion',Kiln='Kiln')
for i,key in enumerate(names):
    role=key[5:]
    material_name='M_FP_Palm' if role=='Skin' else key
    path=dest+'/'+material_name
    if not verify and not ED.does_asset_exist(path):
        m=mat.Material(material_name)
        vc=m.node('VertexColor',-1010,-290)
        if role=='Skin':
            # Centimetres from the source projection. Keep the folds and blood
            # warmth baked into the mesh and layer an 8 cm pore pattern.
            uv=m.node('TextureCoordinate',-2350,70,coordinate_index=0)
            amount=m.node('ScalarParameter',-2320,270,parameter_name='SkinRepeat',default_value=6.944444)
            tiled=m.binary('Multiply',-2110,125,uv,amount)
            def skinmap(code,mode,y):
                tex=mat.texture('FirstPerson/T_Dermis_'+code+'.png',mode)
                assert tex.blueprint_get_size_x()==tex.blueprint_get_size_y()==2048
                out=m.node('TextureSample',-1820,y,texture=tex)
                wire(tiled,out,'UVs')
                return out
            crm=skinmap('CRM',TC.TC_MASKS,50)
            m.outputs[MP.MP_NORMAL]=skinmap('NDX',TC.TC_NORMALMAP,540)
            ao=m.channel(crm,-1140,300,'r')
            m.outputs[MP.MP_AMBIENT_OCCLUSION]=ao
            # Project by bind-space position. Both surfaces of each finger share
            # UV0, so sample separate dorsal and palmar areas with a normal blend.
            def unary(kind,src,x,y,**args):
                n=m.node(kind,x,y,**args)
                wire(src,n)
                return n
            def mask(src,ch,x,y):
                return unary('ComponentMask',src,x,y,r=ch=='r',g=ch=='g',b=ch=='b',a=False)
            def interp(kind,y):
                return unary('VertexInterpolator',m.node(kind,-3760,y),-3530,y)
            pos=interp('PreSkinnedPosition',-1380)
            normal=interp('PreSkinnedNormal',-520)
            xx=mask(pos,'r',-3300,-1440)
            yy=mask(pos,'g',-3300,-997)
            nz=mask(normal,'b',-3300,-520)
            half=m.binary('Multiply',-2830,-1220,unary('Sign',xx,-3080,-1250),.25)
            u=m.binary('Multiply',-3060,-1450,xx,1./36)
            u=m.binary('Add',-2820,-1450,u,.5)
            u=m.binary('Subtract',-2610,-1440,u,half)
            v=m.binary('Add',-3060,-975,yy,50.5)
            v=m.binary('Multiply',-2820,-972,v,1./48)
            v=unary('Clamp',v,-2610,-975,min_default=.006,max_default=.492)
            weight=m.binary('Multiply',-3060,-520,nz,1.12)
            weight=m.binary('Add',-2820,-520,weight,.5)
            weight=unary('Saturate',weight,-2610,-520)
            atlas=mat.texture('FirstPerson/Finish/T_Palm_BR.png',TC.TC_DEFAULT)
            assert atlas.blueprint_get_size_x()==atlas.blueprint_get_size_y()==4096
            def surface(back):
                y=-1440 if back else -950
                vt=m.binary('Add',-2410,-1210,v,.5) if back else v
                coord=m.binary('AppendVector',-2200,y,u,vt)
                s=m.node('TextureSample',-1920,y,texture=atlas)
                wire(coord,s,'UVs')
                return s
            back=surface(True)
            palm=surface(False)
            def blend(pin,y):
                n=m.node('LinearInterpolate',-1360,y)
                wire(back,n,'A',pin)
                wire(palm,n,'B',pin)
                wire(weight,n,'Alpha')
                return n
            m.outputs[MP.MP_BASE_COLOR]=blend('RGB',-1240)
            rough=blend('A',-867)
            micro=m.binary('Subtract',-925,405,m.channel(crm,-1160,430,'g'),.4953)
            micro=m.binary('Multiply',-695,418,micro,.62)
            mixed=m.binary('Add',-483,-800,rough,micro)
            m.outputs[MP.MP_ROUGHNESS]=unary('Clamp',mixed,-245,-800,min_default=.28,max_default=.75)
        elif role in mapids:
            def tile(kind,y):
                t=read('/Game/Workshop/Drought/T_'+mapids[role]+'_'+kind,ue.Texture2D)
                return m.node('TextureSample',-1360,y,texture=t)
            m.outputs[MP.MP_BASE_COLOR]=tile('B',-380)
            m.outputs[MP.MP_NORMAL]=tile('NDX',40)
            packed=tile('ORM',470)
            for j,(channel,pin) in enumerate(zip('rgb',(MP.MP_AMBIENT_OCCLUSION,MP.MP_ROUGHNESS,MP.MP_METALLIC))):
                pick=m.node('ComponentMask',-556,400+140*j,r=channel=='r',g=channel=='g',b=channel=='b',a=False)
                wire(packed,pick)
                m.outputs[pin]=pick
        else:
            m.outputs[MP.MP_BASE_COLOR]=vc
            m.outputs[MP.MP_ROUGHNESS]=m.node('ScalarParameter',-378,-60,parameter_name='Roughness',default_value={'Skin':.52,'Nail':.29,'Brass':.33,'Cuticle':.58}.get(role,.63))
            if role=='Brass':m.outputs[MP.MP_METALLIC]=m.node('Constant',-400,120,r=.84)
        m.commit()
    asset=read(path,ue.Material)
    usage=ue.MaterialUsage.MATUSAGE_SKELETAL_MESH
    if not verify:
        GRAPH.set_base_material_usage(asset,usage,True)
        save(asset)
    if not GRAPH.has_material_usage(asset,usage):raise ValueError('Missing skeletal usage '+key)
    ue.log('TORRID_ARM_MATERIAL '+key+' skeletal usage')
    if verify:
        if role=='Skin':
            atlas=read(dest+'/T_Palm_BR',ue.Texture2D)
            assert atlas.get_editor_property('srgb') and atlas.blueprint_get_size_x()==4096
            for code in ('NDX','CRM'):
                tx=read(dest+'/T_Dermis_'+code,ue.Texture2D)
                assert tx.blueprint_get_size_x()==tx.blueprint_get_size_y()==2048
                assert not tx.get_editor_property('srgb')
            assert GRAPH.get_material_property_input_node(asset,MP.MP_NORMAL)
        assert slots[i].get_editor_property('material_interface')==asset
        err=GRAPH.recompile_material(asset)
        if err:raise RuntimeError(str(err))
    else:
        copy=slots[i].copy()
        copy.set_editor_property('material_interface',asset)
        slots[i]=copy
if not verify:
    mesh.set_editor_property('materials',slots)
    save(skeleton)
    save(mesh)
ue.log('TORRID_ARMS_OK '+str(len(bones))+' bones '+str(len(slots))+' materials '+str(len(data['clips']))+' clips '+('recompile' if verify else 'import'))
