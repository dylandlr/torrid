"""Import the material family for Greater Vey. Leave Court and hero PBR assets alone."""
from pathlib import Path
import json,sys,hashlib,unreal as ue
sys.path.insert(0,str(Path(__file__).resolve().parent))
import materials as mat
import paving_material as paving
import wear_material as wear
from materials import ED,MP,TC,GRAPH,wire,props,save
mat.DEST=dest='/Game/Workshop/Sirocco'
base=mat.ART/'Sirocco'
rows=json.loads((base/'Tiles.json').read_text())
verify='-checknative' in ue.SystemLibrary.get_command_line().lower()
# -SiroccoFinish: build only the weathered and wet variants, from the textures and materials already imported. They
# are new assets, so this runs even while another process holds the base Sirocco assets open.
finish_only='-siroccofinish' in ue.SystemLibrary.get_command_line().lower()
# -WearStrength=<x>: scales the walls' grime and chips (1 = Tools/wear_material.py as written), for side-by-side picks.
import re
_strength=re.search(r'-wearstrength=([0-9.]+)',ue.SystemLibrary.get_command_line().lower())
strength=float(_strength.group(1)) if _strength else 1.
ue.log(f'SIROCCO wear strength {strength}')
if not verify and not ED.does_directory_exist(dest):ED.make_directory(dest)
def tex(name,kind,digest=None):
    path=base/(name+'.png')
    if digest:assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    srgb=kind==TC.TC_BC7
    if verify or finish_only:t=ED.load_asset(dest+'/'+name)
    else:
        t=mat.texture('Sirocco/'+name+'.png',kind)
        props(t,srgb=srgb,flip_green_channel=False,lod_bias=0,max_texture_size=2048)
        save(t)
    assert isinstance(t,ue.Texture2D) and t.blueprint_get_size_x()==t.blueprint_get_size_y()==2048
    assert t.get_editor_property('srgb')==srgb and t.get_editor_property('compression_settings')==kind
    return t
def check(name,used,pins):
    a=ED.load_asset(dest+'/'+name)
    assert isinstance(a,ue.Material) and all(GRAPH.get_material_property_input_node(a,p) for p in pins)
    if verify:
        assert not GRAPH.recompile_material(a)
        assert set(GRAPH.get_material_used_textures(a))==set(used)
    ue.log('SIROCCO PASS '+name)
WALLS=('Lime','Oxide','Travertine','Cedar','Damask')
GROUND=('Setts','Flags')
def build(target,r,maps,wet,worn):
    name=r['name']
    if not verify:
        m=mat.Material(target)
        uv=m.node('TextureCoordinate',-1750,-285,coordinate_index=0)
        pbr=m.node('TextureCoordinate',-1310,310,coordinate_index=1)
        lum=m.node('TextureCoordinate',-1200,740,coordinate_index=2)
        tint=m.node('VertexColor',-755,-440)
        paint,normal,orm=[m.node('TextureSample',-1460,y,texture=t) for y,t in zip((-695,80,445),maps)]
        for t in (paint,normal,orm):wire(uv,t,'UVs')
        rgb=m.binary('Divide',-1180,-580,paint,m.rgb(-1390,-420,r['mean']))
        stain=m.node('LinearInterpolate',-960,-522,const_a=1.,const_alpha=r['mix'])
        wire(rgb,stain,'B')
        color=m.binary('Multiply',-543,-433,tint,stain)
        sat=m.node('Saturate',-305,-435);wire(color,sat)
        grit=m.binary('LinearInterpolate',-650,133,m.channel(pbr,-990,146,'r'),m.channel(orm,-990,370,'g'),const_alpha=.70)
        metal=m.binary('Multiply',-420,437,m.channel(pbr,-765,283,'g'),m.channel(orm,-990,546,'b'))
        light=m.binary('Multiply',-324,779,tint,m.channel(lum,-824,752,'r'))
        ao=m.channel(orm,-545,603,'r')
        m.outputs={MP.MP_BASE_COLOR:sat,MP.MP_NORMAL:normal,MP.MP_ROUGHNESS:grit,MP.MP_METALLIC:metal,
                   MP.MP_AMBIENT_OCCLUSION:ao,MP.MP_EMISSIVE_COLOR:light}
        if name in GROUND:
            paving.coat(m,name,ao)
            if wet:wear.wet(m,paving.read('Lime_B'),ao)
        if worn:wear.wear(m,paving.read('Lime_B'),ao,chips=name!='Cedar',strength=strength)
        m.commit()
    used=maps+[paving.read('Lime_B')] if name in GROUND or worn else maps
    check(target,used,[MP.MP_BASE_COLOR,MP.MP_NORMAL,MP.MP_ROUGHNESS,MP.MP_METALLIC,MP.MP_AMBIENT_OCCLUSION,MP.MP_EMISSIVE_COLOR])
for r in rows:
    name=r['name'];target='M_Dust_'+name
    assert hashlib.sha256((base/(name+'.png')).read_bytes()).hexdigest()==r['source']
    maps=[tex('T_Dust_'+name+'_'+k,c,r['maps'][k]) for k,c in zip(['B','N','ORM'],[TC.TC_BC7,TC.TC_NORMALMAP,TC.TC_MASKS])]
    if not finish_only:build(target,r,maps,False,False)
    # The weathered walls and the wet street are separate finishes (M_Dust_*_Worn, M_Dust_*_Wet), so the plain ones stay
    # as they were: the game loads the worn walls unless -PlainWalls, and the wet street only with -WetStreets.
    if name in WALLS:build(target+'_Worn',r,maps,False,True)
    if name in GROUND:build(target+'_Wet',r,maps,True,False)
for name in ([] if finish_only else ['Kite','Well','Shell','Spire']):
    t=tex(name,TC.TC_BC7)
    target='M_Dust_'+name
    if not verify:
        m=mat.Material(target)
        enamel=m.node('TextureSample',-825,0,texture=t)
        light=m.binary('Multiply',-510,85,enamel,.57)
        m.outputs={MP.MP_BASE_COLOR:enamel,MP.MP_EMISSIVE_COLOR:light,MP.MP_ROUGHNESS:m.node('Constant',-450,340,r=.42)}
        m.commit()
    check(target,[t],[MP.MP_BASE_COLOR,MP.MP_EMISSIVE_COLOR])
assert len(rows)==8
ue.log("SIROCCO_OK")
