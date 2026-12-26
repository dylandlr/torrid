"""Import the surfaces of the new Vey houses (-VeySkins) as /Game/Streets. Nothing else is touched."""
from pathlib import Path
import hashlib,json,sys,unreal as ue
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
import paving_material as paving
from materials import ED,GRAPH,MP,TC,props,save,wire
DEST='/Game/Streets'; OLD='/Game/Workshop/Sirocco'
mat.DEST=DEST; base=mat.ART/'VeySkin'
rows=json.loads((base/'Skins.json').read_text())
verify='-checknative' in ue.SystemLibrary.get_command_line().lower()
if not verify and not ED.does_directory_exist(DEST): ED.make_directory(DEST)
def tex(name,kind,digest):
    path=base/(name+'.png'); assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,name
    srgb=kind==TC.TC_BC7
    if verify:
        t=ED.load_asset(DEST+'/'+name); assert ED.get_metadata_tag(t,'VeySkinDigest')==digest,name+' is not the last bake'
    else:
        old=DEST+'/'+name
        if ED.does_asset_exist(old) and ED.get_metadata_tag(ED.load_asset(old),'VeySkinDigest')!=digest:
            # A new bake: read the picture again into the same asset, as mat.texture keeps what is there.
            job=props(ue.AssetImportTask(),filename=path.as_posix(),destination_path=DEST,destination_name=name,factory=ue.TextureFactory(),automated=True,save=False,replace_existing=True)
            mat.TOOLS.import_asset_tasks([job]); got=job.get_objects(); assert len(got)==1 and got[0].get_path_name().split('.')[0]==old,(name,got)
            ue.log('VEYSKIN AGAIN '+name)
        t=mat.texture('VeySkin/'+name+'.png',kind); ED.set_metadata_tag(t,'VeySkinDigest',digest)
        props(t,srgb=srgb,flip_green_channel=False,lod_bias=0,max_texture_size=2048); save(t)
    assert isinstance(t,ue.Texture2D) and t.blueprint_get_size_x()==t.blueprint_get_size_y()==2048
    assert t.get_editor_property('srgb')==srgb and t.get_editor_property('compression_settings')==kind
    return t
def paved(f):
    # The dust on roads and pavements reads the city's own lime picture.
    mat.DEST=OLD
    try: return f()
    finally: mat.DEST=DEST
relief=(Path(__file__).resolve().parent/'VeyRelief.ush').read_text(encoding='utf-8-sig')
def sunk(m,uv,t,deep):
    # Follow the look down to the height kept in the colour's alpha. The pictures are then read where it lands,
    # with the wall's own screen steps, or a thin blurred line would show at every edge.
    pins={'UV':uv,'Rel':m.node('WorldPosition',-2350,-120,world_position_shader_offset=ue.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE),
          'Face':m.node('VertexNormalWS',-2350,30),'High':m.node('TextureObject',-2350,180,texture=t),'Depth':m.node('Constant',-2350,360,r=deep)}
    shader=m.node('Custom',-2020,-100,description='Vey relief',code=relief,inputs=[props(ue.CustomInput(),input_name=k) for k in pins],output_type=ue.CustomMaterialOutputType.CMOT_FLOAT2)
    for k,n in pins.items(): wire(n,shader,k)
    steps=[]
    for kind,y in(('DDX',-330),('DDY',-230)):
        n=m.node(kind,-1820,y); wire(uv,n); steps.append(n)
    return shader,steps
slab=(Path(__file__).resolve().parent/'VeySlab.ush').read_text(encoding='utf-8-sig')
def slabbed(m,at,bond):
    # No two paving slabs came off the same bed: each gets its own shade, which the picture alone could only repeat.
    pins={'UV':at,'Bond':m.node('Constant4Vector',-1500,-900,constant=ue.LinearColor(*bond))}
    shader=m.node('Custom',-1180,-820,description='Vey slab',code=slab,inputs=[props(ue.CustomInput(),input_name=k) for k in pins],output_type=ue.CustomMaterialOutputType.CMOT_FLOAT1)
    wire(at,shader,'UV'); wire(pins['Bond'],shader,'Bond')
    return shader
def read_at(at,steps,t):
    props(t,mip_value_mode=ue.TextureMipValueMode.TMVM_DERIVATIVE); wire(at,t,'UVs')
    names=[str(n) for n in GRAPH.get_material_expression_input_names(t)]
    for want,n in zip(('DDX','DDY'),steps):
        pin=[q for q in names if want in q.upper()]; assert len(pin)==1,names
        wire(n,t,pin[0])
PINS=[MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_ROUGHNESS,MP.MP_METALLIC,MP.MP_AMBIENT_OCCLUSION,MP.MP_EMISSIVE_COLOR]
for r in rows:
    name=r['name']; target='M_Skin_'+name
    maps=[tex(f'T_Skin_{name}_{k}',c,r['maps'][k]) for k,c in zip(('B','N','ORM'),(TC.TC_BC7,TC.TC_NORMALMAP,TC.TC_MASKS))]
    road=name in('Setts','Flags')
    if not verify:
        # The same graph as the regional finishes, so the houses' paints, lamps and roughness keep their meaning.
        m=mat.Material(target)
        uv=m.node('TextureCoordinate',-2650,-285,coordinate_index=0); pbr=m.node('TextureCoordinate',-1310,310,coordinate_index=1); lum=m.node('TextureCoordinate',-1200,740,coordinate_index=2)
        tint=m.node('VertexColor',-755,-440)
        paint,normal,orm=[m.node('TextureSample',-1460,y,texture=t) for y,t in zip((-695,80,445),maps)]
        if r['deep']:
            at,steps=sunk(m,uv,maps[0],r['deep'])
            for t in(paint,normal,orm): read_at(at,steps,t)
        else:
            for t in(paint,normal,orm): wire(uv,t,'UVs')
        rgb=m.binary('Divide',-1180,-580,paint,m.rgb(-1390,-420,r['mean']))
        stain=m.node('LinearInterpolate',-960,-522,const_a=1.,const_alpha=r['mix']); wire(rgb,stain,'B')
        if r.get('bond'): stain=m.binary('Multiply',-840,-620,stain,slabbed(m,at,r['bond']))
        sat=m.node('Saturate',-305,-435); wire(m.binary('Multiply',-543,-433,tint,stain),sat)
        grit=m.binary('LinearInterpolate',-650,133,m.channel(pbr,-990,146,'r'),m.channel(orm,-990,370,'g'),const_alpha=.70)
        metal=m.binary('Multiply',-420,437,m.channel(pbr,-765,283,'g'),m.channel(orm,-990,546,'b'))
        light=m.binary('Multiply',-324,779,tint,m.channel(lum,-824,752,'r'))
        m.outputs={MP.MP_BASE_COLOR:sat,MP.MP_NORMAL:normal,MP.MP_ROUGHNESS:grit,MP.MP_METALLIC:metal,MP.MP_AMBIENT_OCCLUSION:m.channel(orm,-545,603,'r'),MP.MP_EMISSIVE_COLOR:light}
        if road: paved(lambda:paving.coat(m,name,m.outputs[MP.MP_AMBIENT_OCCLUSION]))
        m.commit()
    made=ED.load_asset(DEST+'/'+target); assert isinstance(made,ue.Material) and all(GRAPH.get_material_property_input_node(made,p) for p in PINS)
    if verify:
        assert not GRAPH.recompile_material(made),target
        assert set(GRAPH.get_material_used_textures(made))==set(maps+([paved(lambda:paving.read('Lime_B'))] if road else [])),target
    ue.log('VEYSKIN PASS '+name)
assert len(rows)==10
ue.log('VEYSKIN_OK')
