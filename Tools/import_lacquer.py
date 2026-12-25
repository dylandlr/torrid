"""Import a steam gun: its model, clips, 4K surface and sounds. The Black Lacquer, the Capstan with -CapstanGun, or one of the blades
with -MendedBlade, -HeronBlade, -ReedsBlade, -CrescentBlade or -TideBlade. The blades have no sounds yet.

Run through Tools/ImportLacquer.ps1. -VerifyLacquer re-reads the saved assets and compiles the materials.
Sources come from Tools/armoury/bake.py and sound.py, in Art/Armoury/BlackLacquer (audio/ below it). Receipt-guarded
like the heron: Verified.json must match the files. A new cut needs Art and Content copies of the old one moved aside.
"""
import unreal as ue
from pathlib import Path
import sys,json,hashlib,shutil,wave
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
from materials import ED,GRAPH,MP,TC,TOOLS,props,save as keep
cmd=ue.SystemLibrary.get_command_line().lower()
verify='-verifylacquer' in cmd
# Length over all of each blade in cm, and the most it may be high.
BLADES={'Mended':(51.5,8),'Heron':(51.7,6),'Reeds':(51.7,6),'Crescent':(50.5,9),'Tide':(51.3,6)}
NAME='Capstan' if '-capstangun' in cmd else next((b for b in BLADES if '-%sblade'%b.lower() in cmd),'BlackLacquer');BLADE=NAME in BLADES
# Overall size and tolerance, a bone no clip moves at its start and its place, cues.
SIZE,PROBE,MUZZLE,CUE,TAKES=(((BLADES[NAME][0],.4),(0,6),(0,BLADES[NAME][1])),'frame',(-7,0,0),None,0) if BLADE else {'BlackLacquer':(((28.8,.4),(0,6),(0,18)),'muzzle',(18,0,0),'Lacquer',6),'Capstan':(((29.5,1.5),(0,8),(0,28)),'muzzle',(7.7,0,-1.74),'Capstan',5)}[NAME]
# The blades live in a plugin: Content is a link to the main checkout where it is built, so nothing of them may go to /Game.
PLUGIN='/ThenarHands/' if BLADE else None
dest=mat.DEST=PLUGIN+NAME if PLUGIN else '/Game/Workshop/Armoury/'+NAME
def save(asset):
    if PLUGIN and not asset.get_path_name().startswith(PLUGIN):raise RuntimeError('Refused to save '+asset.get_path_name())
    keep(asset)
mat.save=save                                               # materials.py saves through its own name
base=mat.ART/'Armoury'/NAME
man=json.loads((base/(NAME+'.json')).read_text())
if not verify and not ED.does_directory_exist(dest) and not ED.make_directory(dest) and PLUGIN:raise RuntimeError('The ThenarHands plugin is not mounted')
if PLUGIN:ue.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/ThenarHands','/Game/Court'],True)      # a commandlet may not have scanned them yet
def read(path,kind):
    obj=ED.load_asset(path)
    if not isinstance(obj,kind):raise ValueError((path,kind,obj))
    return obj
CUES=[CUE+'Shot%d'%i for i in range(1,TAKES+1)]+[CUE+'Dry',CUE+'Reload',CUE+'Draw'] if CUE else []
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
signature={k:digest(base/(k+'.fbx')) for k in man['assets']}
for k,v in man['assets'].items():assert signature[k]==v['sha'],k+' does not match '+NAME+'.json: export again'
for k in ['T_%s_%s.png'%(NAME,r) for r in ('D','N','ORM','E')]+['audio/%s.wav'%c for c in CUES]:signature[k]=digest(base/k)
receipt=base/'Verified.json';pending=base/'Pending.json'
if receipt.exists() or pending.exists():
    assert signature==json.loads((receipt if receipt.exists() else pending).read_text()),'Changed sources: move the old import aside first'
elif not verify:pending.write_text(json.dumps(signature))
else:raise RuntimeError('No import receipt')

def fbx(name,bind=None):
    target=dest+'/'+name
    kind=ue.SkeletalMesh if name.startswith('SK_') else ue.AnimSequence
    if ED.does_asset_exist(target) or verify:return read(target,kind)
    opt=ue.FbxImportUI();skin=kind==ue.SkeletalMesh
    props(opt,automated_import_should_detect_type=False,import_as_skeletal=True,import_mesh=skin,import_animations=not skin,
          create_physics_asset=False,import_materials=False,import_textures=False,override_full_name=True,
          mesh_type_to_import=(ue.FBXImportType.FBXIT_SKELETAL_MESH if skin else ue.FBXImportType.FBXIT_ANIMATION))
    if skin:
        obj=opt.get_editor_property('skeletal_mesh_import_data')
        props(obj,vertex_color_import_option=ue.VertexColorImportOption.IGNORE,import_morph_targets=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,convert_scene=True,convert_scene_unit=True,use_t0_as_ref_pose=False)
    else:
        props(opt,skeleton=bind)
        obj=opt.get_editor_property('anim_sequence_import_data')
        props(obj,use_default_sample_rate=False,custom_sample_rate=man['fps'],remove_redundant_keys=False,import_bone_tracks=True,convert_scene=True,convert_scene_unit=True)
    job=props(ue.AssetImportTask(),filename=(base/(name+'.fbx')).as_posix(),destination_path=dest,destination_name=name,
              factory=ue.FbxFactory(),automated=True,replace_existing=False,save=True,options=opt)
    TOOLS.import_asset_tasks([job])
    return read(target,kind)

USAGE=(ue.MaterialUsage.MATUSAGE_SKELETAL_MESH,)
maps={}
for role,kind in (('D',TC.TC_BC7),('ORM',TC.TC_MASKS),('N',TC.TC_NORMALMAP),('E',TC.TC_BC7)):
    name='T_%s_%s'%(NAME,role)
    if verify or ED.does_asset_exist(dest+'/'+name):t=read(dest+'/'+name,ue.Texture2D)
    else:
        t=mat.texture('Armoury/%s/%s.png'%(NAME,name),kind)
        props(t,srgb=role in 'DE',max_texture_size=4096,lod_bias=0,
              lod_group=ue.TextureGroup.TEXTUREGROUP_WEAPON_NORMAL_MAP if role=='N' else ue.TextureGroup.TEXTUREGROUP_WEAPON)
        if role=='N':props(t,flip_green_channel=True)      # baked green up, the engine wants green down
        save(t)
    assert t.blueprint_get_size_x()==4096==t.blueprint_get_size_y(),name
    assert t.get_editor_property('srgb')==(role in 'DE'),name
    if role=='N':assert t.get_editor_property('flip_green_channel'),name
    maps[role]=t
def surface(name,fn,sides):
    if not verify:
        m=mat.Material(name);fn(m)
        for usage in USAGE:GRAPH.set_base_material_usage(m.asset,usage,True)
        m.commit();props(m.asset,two_sided=sides);save(m.asset)
    s=read(dest+'/'+name,ue.Material)
    assert all(GRAPH.has_material_usage(s,u) for u in USAGE) and s.get_editor_property('two_sided')==sides,name
    if verify:assert not GRAPH.recompile_material(s),name
    return s
SKY=read('/Game/Court/qwantani_sunset_puresky_4k',ue.TextureCube)
def mirror(m,y,orm,gain,wall,calm=0.):
    """What the metal would mirror: Tools/GunMirror.ush. Mirror scales it, so a level can turn it down."""
    pins={'Ray':m.node('ReflectionVectorWS',-1400,y),'Orm':orm,'Sky':m.node('TextureObject',-1400,y+140,texture=SKY,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
          'Turn':m.node('Constant',-1400,y+280,r=72.),'Tint':m.rgb(-1400,y+380,(1.,.90,.78)),'Floor':m.rgb(-1400,y+520,(.42,.31,.22)),'Wall':m.rgb(-1400,y+780,wall),
          'Gain':m.node('ScalarParameter',-1400,y+660,parameter_name='Mirror',default_value=gain),
          'Up':m.node('VertexNormalWS',-1400,y+900),'Calm':m.node('Constant',-1400,y+1020,r=calm)}
    shader=m.node('Custom',-1020,y+200,description='Gun mirror',code=(Path(__file__).resolve().parent/'GunMirror.ush').read_text(encoding='utf-8-sig'),
                  inputs=[props(ue.CustomInput(),input_name=k) for k in pins],output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3)
    for pin,n in pins.items():mat.wire(n,shader,pin)
    return shader
def pulse(m,e,base,metal):
    """The heat of a spent ampoule running through the cracks: Tools/GunPulse.ush, driven by Source/Torrid/GunFX.cpp. Undriven it looks as baked."""
    rest=m.node('VertexInterpolator',-1700,1500);mat.wire(m.node('PreSkinnedPosition',-1900,1500),rest)
    pins={'E':e,'Base':base,'Metal':metal,'Rest':rest}
    for j,(pin,name,value) in enumerate((('Ahead','PulseAhead',(1.,0.,0.)),('From','PulseFrom',(74.5,9.4,-2.)),('Front','PulseFront',-1.),('Power','PulsePower',0.),('Slow','PulseRest',-1.),
                                         ('SlowPower','PulseRestPower',0.),('Swell','PulseSwell',0.),('Charge','PulseCharge',1.),('Clock','PulseClock',0.),('Gain','PulseGain',1.),('Bolt','PulseBolt',(9.,0.,0.)))):
        pins[pin]=(m.node('VectorParameter',-1700,1620+90*j,parameter_name=name,default_value=ue.LinearColor(*value,0.)) if isinstance(value,tuple)
                   else m.node('ScalarParameter',-1700,1620+90*j,parameter_name=name,default_value=value))
    import gunfx                                            # only the pistol needs the effects' files
    shader=m.node('Custom',-1200,1500,description='Heat in the cracks',code=gunfx.PULSE,inputs=[props(ue.CustomInput(),input_name=k) for k in pins],output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3)
    for pin,n in pins.items():mat.wire(n,shader,pin)
    return shader
def lacquer(m):
    def sample(role,y,kind):return m.node('TextureSample',-1020,y,texture=maps[role],sampler_type=kind)
    ST=ue.MaterialSamplerType
    d,n=sample('D',-420,ST.SAMPLERTYPE_COLOR),sample('N',700,ST.SAMPLERTYPE_NORMAL)
    orm,e=sample('ORM',-40,ST.SAMPLERTYPE_MASKS),sample('E',330,ST.SAMPLERTYPE_COLOR)
    m.outputs[MP.MP_NORMAL]=n
    # The bake shades crevices of a gun this crowded to a third on average, which would also kill the metal's reflections.
    shade=m.node('Power',-420,-160,const_exponent=.5);mat.wire(m.channel(orm,-620,-160,'r'),shade,'Base');m.outputs[MP.MP_AMBIENT_OCCLUSION]=shade
    m.outputs[MP.MP_ROUGHNESS]=m.channel(orm,-620,0,'g')
    metal=m.outputs[MP.MP_METALLIC]=m.channel(orm,-620,160,'b')
    # The Capstan's steel is baked at .30 where real steel is near .55. Lift brings the bare metal up without another bake.
    gain=m.binary('Add',-420,-600,m.binary('Multiply',-560,-600,metal,m.node('ScalarParameter',-760,-600,parameter_name='Lift',default_value=.6 if NAME=='Capstan' else 0.)),1.)
    base=m.node('Saturate',-120,-420);mat.wire(m.binary('Multiply',-280,-420,d,gain),base)
    if NAME!='Capstan':
        # The street's sky light is blue, about three times as strong in blue as in red, and gold under it looks cream (trial13). Gild takes that out of the gold leaf alone.
        gild=m.node('Custom',60,-560,description='Gold under a blue sky',code='return Base*lerp(float3(1,1,1),Gild.rgb,saturate(Metal*2-1)*smoothstep(.45,.70,(Base.r-Base.b)/max(Base.r,.02))*smoothstep(.10,.30,Base.r));',
                    inputs=[props(ue.CustomInput(),input_name=k) for k in ('Base','Metal','Gild')],output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3)
        for pin,n in (('Base',base),('Metal',metal),('Gild',m.node('VectorParameter',-120,-700,parameter_name='Gild',default_value=ue.LinearColor(.95,.65 if BLADE else .58,.22 if BLADE else .20,0.)))):mat.wire(n,gild,pin)
        base=gild
    m.outputs[MP.MP_BASE_COLOR]=base
    # The brine's own light. Glow lets a level turn it down without another bake.
    if NAME=='BlackLacquer':e=pulse(m,e,d,metal)
    glow=m.binary('Multiply',-420,330,e,m.node('ScalarParameter',-700,470,parameter_name='Glow',default_value=6. if BLADE else 4. if NAME=='Capstan' else 2.))
    m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Add',-160,330,glow,m.binary('Multiply',-420,1000,mirror(m,1000,orm,1.2 if NAME=='Capstan' else .8,(.07,.05,.035),1. if NAME=='Capstan' else 0.),m.binary('Multiply',-700,1000,base,metal)))
def glass(m):
    props(m.asset,blend_mode=ue.BlendMode.BLEND_TRANSLUCENT,translucency_lighting_mode=ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    m.outputs[MP.MP_ROUGHNESS]=m.node('Constant',-320,-80,r=.06)
    m.outputs[MP.MP_SPECULAR]=m.node('Constant',-320,80,r=.5)
    edge=m.node('Fresnel',-760,260,exponent=3.,base_reflect_fraction=.05)
    # The very rim is dark, as in thick glass, with a bright line inside it: one shows against the sky, the other against the floor.
    rim=m.node('OneMinus',-560,-120);mat.wire(m.node('Fresnel',-760,-120,exponent=9.,base_reflect_fraction=0.),rim)
    m.outputs[MP.MP_BASE_COLOR]=m.binary('Multiply',-320,-300,m.rgb(-560,-300,(.55,.72,.70)),rim)
    m.outputs[MP.MP_OPACITY]=m.binary('Add',-320,260,m.binary('Multiply',-540,260,edge,.75),.08)
    m.outputs[MP.MP_EMISSIVE_COLOR]=m.binary('Multiply',-320,600,mirror(m,600,m.rgb(-1400,460,(1.,.06,0.)),1.,(.6,.5,.4)),m.binary('Multiply',-520,600,edge,rim))      # else the glass is lost against a bright street
palette={'M_'+NAME:surface('M_'+NAME,lacquer,False),'M_ArmouryGlass':surface('M_ArmouryGlass',glass,False)}      # each gun keeps its own copy of the glass

mesh=fbx('SK_'+NAME)
skeleton=mesh.get_editor_property('skeleton')
component=ue.SkeletalMeshComponent();component.set_skinned_asset_and_update(mesh)
names={str(component.get_bone_name(j)) for j in range(component.get_num_bones())}
assert names==set(man['bones']),names^set(man['bones'])
slots=mesh.get_editor_property('materials')
assert len(slots)==len(man['slots']),len(slots)
for j,slot in enumerate(slots):
    tag=str(slot.get_editor_property('material_slot_name')).split('.')[0]
    assert tag in palette,tag
    if verify:assert slot.get_editor_property('material_interface')==palette[tag],tag
    else:
        val=slot.copy();props(val,material_interface=palette[tag]);slots[j]=val
if not verify:props(mesh,materials=slots)
# Lighter versions for a pistol on a table or in someone else's hand. The player's own always draws the full one.
LODS=4
edit=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
if not verify and edit.get_lod_count(mesh)<LODS:assert edit.regenerate_lod(mesh,LODS,True,False),'levels of detail'
assert edit.get_lod_count(mesh)==LODS
points=[edit.get_num_verts(mesh,j) for j in range(LODS)]
assert all(b<a for a,b in zip(points,points[1:])),points
if not verify:save(mesh);save(skeleton)
size=mesh.get_bounds().box_extent*2
assert abs(size.x-SIZE[0][0])<SIZE[0][1] and size.y<SIZE[1][1] and size.z<SIZE[2][1],('Expected %.1f cm along X'%SIZE[0][0],size)
for k,v in man['assets'].items():
    if not k.startswith('A_'):continue
    anim=fbx(k,skeleton)
    assert anim.get_editor_property('skeleton')==skeleton,k
    assert abs(anim.get_play_length()-(v['frames']-1)/man['fps'])<.002,(k,anim.get_play_length())
    # A clip in other units than the mesh plays, but draws the gun a hundredth of its size.
    look=ue.AnimPoseExtensions;opt=ue.AnimPoseEvaluationOptions();opt.set_editor_property('optional_skeletal_mesh',mesh)
    pose=look.get_anim_pose_at_time(anim,0.,opt);world=ue.AnimPoseSpaces.WORLD
    for bone in ('root',PROBE):
        for t in (look.get_bone_pose(pose,bone,world),look.get_ref_bone_pose(pose,bone,world)):
            assert (t.scale3d-ue.Vector(1,1,1)).length()<.001 and abs(t.translation.x-(MUZZLE[0] if bone==PROBE else 0))<.05 and abs(t.translation.z-(MUZZLE[2] if bone==PROBE else 0))<.05,(k,bone,t)
    if not verify:save(anim)
# TideAudio reads plain stereo 44.1 kHz files beside the content, not sound assets.
audio=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_content_dir()))/'AudioSource'
for cue in CUES:
    source,target=base/'audio'/(cue+'.wav'),audio/(cue+'.wav')
    with wave.open(str(source)) as w:assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(2,2,44100),cue
    if not verify and not target.exists():audio.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    assert digest(target)==digest(source),cue+' in Content/AudioSource is another take'
if verify:
    receipt.write_text(json.dumps(signature,indent=2))
    if pending.exists():pending.unlink()
ue.log('LACQUER_OK %d assets, lods %s, size %.1f x %.1f x %.1f cm'%(len(man['assets']),points,size.x,size.y,size.z))
