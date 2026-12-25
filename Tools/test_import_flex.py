"""Run import_flex.py outside Unreal against small stand-ins and check what it builds, reuses and refuses."""
from pathlib import Path
import hashlib,json,shutil,tempfile
import numpy as np
from test_import_tessera import R,Thing,SkeletalMesh,Material,Texture2D,stand_in
OUT='/ThenarHands/Flex/SK_ThenarFlex';BONE=OUT+'_Skeleton';HAND='/ThenarHands/Hand/SK_Thenar'
SHAPES=[f'{n}_{s}' for s in 'RL' for n in ['fist']+[f'roll_{d}_0{j}' for d in('thumb','index','middle','ring','pinky') for j in(2,3)]]
class Shaped(SkeletalMesh):
    names=SHAPES
    def get_all_morph_target_names(self):return ['SK_ThenarFlex_'+n for n in self.names]
def wear(path,skeleton,surface):return Shaped(path,skeleton=skeleton,materials=[Thing(material_slot_name='M_Thenar',material_interface=surface)])
SKIN='/ThenarHands/Hand/M_Thenar'
def project(morphs=True,skin=SKIN):return {HAND:wear(HAND,'bones',Material(skin,morphs=morphs))}
RELIEF,CREASED='/ThenarHands/Flex/Creases','/ThenarHands/Flex/M_ThenarFolds'
class Node(Thing):
    def __init__(self,kind):super().__init__(kind);self.pins={}
PINS=dict(DotProduct='AB',Multiply='AB',LinearInterpolate=('A','B','Alpha'),PreSkinnedPosition='',VectorParameter='',ScalarParameter='',Constant3Vector='',TextureSample=('Coordinates',))
def value(n,see,vertex=False):
    """What a node gives at a point: a small stand-in for the shader, which also refuses what only the other half of it can do."""
    k=n.path;g=lambda pin:value(n.pins[pin],see,vertex or k=='VertexInterpolator')
    assert vertex or k!='PreSkinnedPosition','Only the vertex shader knows the place at rest'
    if k in('Skin','Glow','PreSkinnedPosition'):return see[k]
    if k=='TextureSample':assert not vertex and n.props['sampler_type']=='masks' and n.props['texture'].path==RELIEF;return see[k]
    if k=='ScalarParameter':return see.get(n.props['parameter_name'],n.props['default_value'])
    if k in('VectorParameter','Constant3Vector'):return np.array(see.get(n.props.get('parameter_name'),n.props.get('default_value',n.props.get('constant')))[:3],float)
    if k=='ComponentMask':return g('')[['r','g','b'].index(*[c for c in 'rgba' if n.props[c]])]
    if k=='VertexInterpolator':return g('')
    if k=='Saturate':return np.clip(g(''),0,1)
    a,b=g('A'),g('B')
    if k=='LinearInterpolate':return a+(b-a)*g('Alpha')
    return {'DotProduct':np.dot,'Multiply':np.multiply}[k](a,b)
def run(assets,command='',bones=79,skeleton=None,faulty=()):
    def more(ue,materials,did):
        ED,GRAPH=materials.ED,materials.GRAPH;ue.LinearColor=lambda *v:v;ue.MaterialSamplerType.SAMPLERTYPE_MASKS='masks'
        def texture(name,kind):
            assert materials.DEST=='/ThenarHands/Flex' and (materials.ART/name).exists();p=materials.DEST+'/'+name[:-4]
            did['built'].append(p);return assets.setdefault(p,Texture2D(p,compression_settings=kind,srgb=True))
        materials.texture=texture
        def copy(a,b):did['built'].append(b);old=assets[a];assets[b]=Material(b,**{**old.props,'colour':old.props.get('colour') or Node('Skin'),'glow':old.props.get('glow') or Node('Glow')});return assets[b]
        assets.setdefault(SKIN,assets[HAND].props['materials'][0].props['material_interface'] if HAND in assets else None);ED.duplicate_asset.side_effect=copy
        def create(skin,kind,x,y):assert skin.path==CREASED,'The plain skin must stay as it is';return Node(kind[len('MaterialExpression'):])
        for k in('PreSkinnedPosition','VectorParameter','ScalarParameter','DotProduct','Saturate','LinearInterpolate','Multiply','VertexInterpolator','TextureSample','ComponentMask','Constant3Vector'):setattr(ue,'MaterialExpression'+k,'MaterialExpression'+k)
        GRAPH.create_material_expression.side_effect=create
        def wire(a,b,pin='',output=''):assert pin in PINS.get(b.path,('',)),(b.path,pin);assert output==('RGB' if a.path in('Skin','Glow') else ''),'The colour comes from a pin of its own';b.pins[pin]=a
        materials.wire=wire
        def part(prop):return {materials.MP.MP_BASE_COLOR:'colour',materials.MP.MP_SUBSURFACE_COLOR:'glow'}[prop]
        def connect(n,out,prop):did['skin'].props[part(prop)]=n;return True
        def under(skin,prop):did['skin']=skin;return skin.props[part(prop)]
        GRAPH.connect_material_property.side_effect=connect;GRAPH.get_material_property_input_node.side_effect=under;GRAPH.get_material_property_input_node_output_name.side_effect=lambda skin,prop:'RGB'
        GRAPH.recompile_material.side_effect=lambda m:list(faulty);GRAPH.get_material_used_textures.side_effect=lambda m:[assets[RELIEF]] if m.path==CREASED else []
        GRAPH.has_material_usage.side_effect=lambda m,u:m.props['morphs']
        GRAPH.set_base_material_usage.side_effect=lambda m,u,on:m.props.update(morphs=on)
        ue.SkeletalMeshComponent.return_value.get_num_bones.return_value=bones
    command=command or ('-Again' if OUT in assets else '')   # a mesh that is there already has its build settings
    return stand_in(SCRIPT,assets,'Thenar',command,made=lambda p:wear(p,skeleton or Thing(BONE),None),extend=more)
if __name__=='__main__':
    assert __debug__
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);SCRIPT=temp/'Tools/import_flex.py';art=temp/'Art/Rill/ThenarFlex'
        SCRIPT.parent.mkdir();art.mkdir(parents=True);shutil.copy(R/'Tools/import_flex.py',SCRIPT)
        def source(data,bones=79,**more):
            (art/'SK_ThenarFlex.fbx').write_bytes(data);(art/'Fit.json').write_text(json.dumps(dict(fbx=hashlib.sha256(data).hexdigest(),bones=bones,**more)))
        source(b'hand');assets=project();did,error=run(assets);assert not error,error
        assert did['imported']==[(OUT,'ThenarFlex/SK_ThenarFlex.fbx')] and did['saved']==[BONE,OUT] and not did['autosaved'] and not did['built'],did
        assert assets[OUT].props['materials'][0].props['material_interface'].path==SKIN
        for flag in('-Again','-CheckFlex'):
            did,error=run(assets,flag);assert not error and not did['imported'] and not did['saved'],error
        source(b'other');did,error=run(assets,'-CheckFlex');assert 'different FBX' in str(error)
        did,error=run(assets);assert 'different FBX' in str(error) and not did['saved']
        (art/'SK_ThenarFlex.fbx').write_bytes(b'damaged');did,error=run(project());assert isinstance(error,AssertionError) and not did['imported']
        source(b'hand');did,error=run({});assert HAND in str(error) and not did['imported']
        # The skin gets leave for morph targets once. A skin outside the plugin is not touched on disk, and the check changes nothing.
        a=project(False);did,error=run(a);assert not error and did['saved']==[SKIN,BONE,OUT] and a[HAND].props['materials'][0].props['material_interface'].props['morphs'],error
        a[HAND].props['materials'][0].props['material_interface'].props['morphs']=False;did,error=run(a,'-CheckFlex');assert 'morph targets' in str(error) and not did['saved']
        did,error=run(project(False,'/Game/Skin'));assert 'Refused' in str(error) and not did['saved'] and not did['imported']
        # Never merged into the hands' skeleton, never saved outside the plugin, never short of bones.
        did,error=run(project(),skeleton=Thing('/Game/Workshop/FirstPerson/Bones'));assert 'Refused' in str(error) and not did['saved']
        a=project();shared=Thing('/ThenarHands/Hand/Bones');a[HAND].props['skeleton']=shared;did,error=run(a,skeleton=shared);assert 'shared skeleton' in str(error)
        did,error=run(project(),bones=51);assert isinstance(error,AssertionError)
        # The hand without helpers has 51, and then 79 is wrong.
        source(b'hand',51);did,error=run(project(),bones=51);assert not error and did['saved']==[BONE,OUT],error
        did,error=run(project());assert isinstance(error,AssertionError)
        # Without helpers the four thumb shapes move nothing and Unreal drops them. Any other shape has to arrive, and with helpers all do.
        still=[n for n in SHAPES if 'thumb' not in n];Shaped.names=still;did,error=run(project(),bones=51);assert not error and did['saved']==[BONE,OUT],error
        Shaped.names=[n for n in still if n!='fist_L'];did,error=run(project(),bones=51);assert isinstance(error,AssertionError) and 'fist_L' in str(error)
        Shaped.names=still;source(b'hand',51,empty=[]);did,error=run(project(),bones=51);assert 'roll_thumb_02_L' in str(error)
        source(b'hand',51,empty=['fist_L']);did,error=run(project(),bones=51);assert 'Only the thumb' in str(error)
        source(b'hand');did,error=run(project());assert 'roll_thumb_02_L' in str(error);Shaped.names=SHAPES
        source(b'hand',60);did,error=run(project(),bones=60);assert isinstance(error,AssertionError);source(b'hand')
        Shaped.names=SHAPES[:-1];did,error=run(project());assert isinstance(error,AssertionError) and SHAPES[-1] in str(error);Shaped.names=SHAPES
        did,error=run(project(),'-CheckFlex');assert error and not did['saved']
        # With a picture of the folds the mesh wears a copy of the skin that shows them, a mesh already there too. The plain skin stays as it is.
        picture=art/'Creases.png';look=lambda a:a[OUT].props['materials'][0].props['material_interface'].path;a=project();did,error=run(a);assert not error and look(a)==SKIN and RELIEF not in a
        picture.write_bytes(b'folds');did,error=run(a);assert not error and not did['imported'] and did['saved']==[RELIEF,CREASED,BONE,OUT] and look(a)==CREASED,(error,did)
        assert a[HAND].props['materials'][0].props['material_interface'].path==SKIN and 'colour' not in a[SKIN].props and not a[RELIEF].props['srgb'] and any('skin folds' in str(x) for x in did['log'])
        # Each hand's folds follow its own fist, whichever way an importer turned the hands. An open hand keeps its colour.
        end,glow=(a[CREASED].props[k] for k in('colour','glow'));deep=np.array((.42,.10,.07));rng=np.random.default_rng(1)
        for _ in range(40):
            way=rng.normal(size=3);way/=np.linalg.norm(way);turn=np.linalg.svd(way[None])[2][1:];right=rng.random()<.5
            under,fold=rng.random((2,3));L,Q=rng.random(2);D=rng.uniform(.5,3)
            see=dict(Skin=under,TextureSample=fold,PreSkinnedPosition=way*rng.uniform(5,30)*(1 if right else -1)+rng.uniform(-60,60,2)@turn,FoldAxis=way,FoldLeft=L,FoldRight=Q,FoldDepth=D)
            want=under*(1+(deep-1)*min(1,fold[0]*D*(Q if right else L)));assert np.abs(value(end,see)-want).max()<1e-9
            cast=rng.random(3);tinted={**see,'SkinTint':cast,'Glow':under[::-1]};assert np.abs(value(end,tinted)-want*cast).max()<1e-9 and np.abs(value(glow,tinted)-under[::-1]*cast).max()<1e-9,'The tint has to turn both colours'
            assert np.abs(value(glow,{**see,'Glow':under})-under).max()<1e-12,'Without the game code the skin keeps its colour'
            see.update(FoldLeft=0,FoldRight=0);assert np.abs(value(end,see)-under).max()<1e-12,'An open hand shows no folds'
        assert np.abs(value(end,dict(Skin=under,TextureSample=fold,PreSkinnedPosition=way*20))-under).max()<1e-12,'Without the game code there are none either'
        for flag in('','-CheckFlex'):
            did,error=run(a,flag);assert not error and not did['imported'] and not did['saved'] and not did['built'],(flag,error,did)
        did,error=run(a,'-CheckFlex',faulty=['bad node']);assert 'compile' in str(error)
        picture.write_bytes(b'other');did,error=run(a);assert 'different picture' in str(error) and not did['saved'] and not did['built']
        did,error=run(a,'-CheckFlex');assert 'different picture' in str(error)
        # The check can run without the art. An import without it goes back to the plain skin and keeps the folds for later.
        picture.unlink();did,error=run(a,'-CheckFlex');assert not error,error
        did,error=run(a);assert not error and did['saved']==[BONE,OUT] and look(a)==SKIN and CREASED in a,(error,did)
        picture.write_bytes(b'folds');did,error=run(a,'-CheckFlex');assert isinstance(error,AssertionError);did,error=run(a);assert not error and look(a)==CREASED and not did['built'],error
        a=project();did,error=run(a);assert not error and did['imported'] and did['saved']==[RELIEF,CREASED,BONE,OUT] and look(a)==CREASED,(error,did)
        a=project();a[CREASED]=Material(CREASED);did,error=run(a);assert 'different picture' in str(error) and not did['built']
    print('PASS import_flex.py')
