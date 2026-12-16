"""Fit the 4K Kohl meshes onto each complete Livery performance.
Use blender -b --factory-startup --disable-autoexec -t 3 --python-exit-code 1 -P Tools/kohl_stage.py -- Brine --render
Run one edition per process for driver and memory isolation.
"""
import os,sys,bpy,hashlib,json
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[1]
ART=R/'Art/Player/Loom'
K=R/'Art/Player/Kohl'
OCHRE='--ochre' in sys.argv
SIENNA=OCHRE or '--sienna' in sys.argv
PATINA=SIENNA or '--patina' in sys.argv
UMBER=PATINA or '--umber' in sys.argv
FLAX=UMBER or '--flax' in sys.argv
SILK=FLAX or '--silk' in sys.argv
ENAMEL=SILK or '--enamel' in sys.argv
SABLE=ENAMEL or '--sable' in sys.argv
FABRIC=R/'Art/Player/Patina'
FITTING=R/'Art/Player/Sienna'
H=R/'Art/Player/Ochre' if OCHRE else FITTING if SIENNA else FABRIC if PATINA else R/'Art/Player/Umber' if UMBER else R/'Art/Player/Flax' if FLAX else R/'Art/Player/Silk' if SILK else R/'Art/Player/Enamel' if ENAMEL else R/'Art/Player/Sable' if SABLE else K
FACE='SK_Rigger_'+H.name
OUT=R/'Previews'/H.name
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def images(ed):
    if SABLE:yield R/'Art/Player/Sable/VeilBase.png'
    for name in ('FoldBase','FoldMasks','FoldNormal'):yield (H if OCHRE else K)/(name+'.png')
    yield (FITTING if SIENNA else ART)/'StromaBase.png'
    for name in ('Skin','Weft','Grain','Strand')+(('Alloy',) if PATINA else ()):
        d=(H if PATINA else ART)/ed if name=='Skin' else FABRIC if PATINA and name!='Strand' else ART
        for tag in ('Masks','Normal') if name=='Strand' else ('Masks','Normal','Base'):
            yield d/(name+tag+'.png')

def iris_pigment(ed):
    if SIENNA:return (.74,.63,.53) if ed=='Brine' else (.59,.38,.34)
    if SABLE:return (.87,.75,.63) if ed=='Brine' else (.69,.43,.4)
    return (1.17,1.12,1.06) if ed=='Brine' else (1.05,.81,.74)
def set_surface(mat,obj,key,ed):
    """Construct the UE mask conventions in scene-linear Cycles nodes."""
    if key in ('Lash','Meniscus','Whisker','Enamel','Silk','Brow','Chased','Faience'):return
    fold=key=='Fold'
    if fold:key='Head'
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    link=tree.links.new
    def node(kind,name,x,y):
        n=tree.nodes.new('ShaderNode'+kind)
        n.name=n.label=name;n.location=(x,y)
        return n
    def product(a,b,name,x,y):
        n=node('MixRGB',name,x,y)
        n.blend_type='MULTIPLY';n.inputs[0].default_value=1
        for i,v in enumerate((a,b),1):
            if isinstance(v,tuple):n.inputs[i].default_value=(*v,1)
            else:link(v,n.inputs[i])
        return n.outputs[0]
    def mul(a,factor,name,x,y):
        n=node('Math',name,x,y);n.operation='MULTIPLY';n.inputs[1].default_value=factor
        link(a,n.inputs[0]);return n.outputs[0]
    out=node('OutputMaterial','Loom surface',920,300)
    bs=node('BsdfPrincipled',key,550,300)
    link(bs.outputs[0],out.inputs['Surface'])
    bs.inputs['Specular IOR Level'].default_value=dict(Head=.29,VeyFace=.27,Groom=.31,Twill=.31,Leather=.39).get(key,.37)
    if key not in ('Head','Iris'):
        dye=node('VertexColor','Linear pigment',-1100,780)
        dye.layer_name=obj.data.color_attributes[0].name
        rgb=dye.outputs['Color']
    if key in ('Twill','Leather','Head','Groom') or (PATINA and key=='Brass'):
        pattern='Fold' if fold else dict(Twill='Weft',Leather='Grain',Head='Skin',Groom='Strand',Brass='Alloy')[key]
        def texture(tag,y):
            d=(H if OCHRE else K) if fold else (H if PATINA else ART)/ed if key=='Head' else FABRIC if PATINA and key!='Groom' else ART
            n=node('TexImage',pattern+' '+tag,-1140,y)
            n.image=bpy.data.images.load(str(d/(pattern+tag+'.png')),check_existing=True)
            n.image.filepath=bpy.path.relpath(str(d/(pattern+tag+'.png')))
            n.image.colorspace_settings.name='sRGB' if tag=='Base' else 'Non-Color'
            return n.outputs[0]
        masks=node('SeparateColor','Opacity, roughness, pigment' if key=='Groom' else 'Occlusion, roughness, '+('scatter' if key=='Head' else 'metal'),-745,80)
        link(texture('Masks',80),masks.inputs[0])
        link(masks.outputs[1],bs.inputs['Roughness'])
        channels=node('SeparateColor','DirectX components',-745,-335)
        link(texture('Normal',-335),channels.inputs[0])
        neg=node('Math','Reverse green',-501,-467)
        neg.operation='SUBTRACT';neg.inputs[0].default_value=1
        link(channels.outputs[1],neg.inputs[1])
        joined=node('CombineColor','Blender tangent space',-270,-345)
        for k,src in enumerate([channels.outputs[0],neg.outputs[0],channels.outputs[2]]):link(src,joined.inputs[k])
        normal=node('NormalMap','Microsurface',12,-352)
        link(joined.outputs[0],normal.inputs['Color'])
        link(normal.outputs[0],bs.inputs['Normal'])
        if key=='Groom':
            tint=(.034,.028,.024) if ed=='Brine' else (.079,.026,.021)
            rgb=product(rgb,tint,'Root tint',-685,597)
            rgb=product(rgb,masks.outputs[2],'Pigment',-334,440)
            clip=node('Math','Mask at 0.18',-225,20)
            clip.operation='GREATER_THAN';clip.inputs[1].default_value=.18
            link(masks.outputs[0],clip.inputs[0]);link(clip.outputs[0],bs.inputs['Alpha'])
            mat.surface_render_method='DITHERED'
        else:
            base=texture('Base',465)
            rgb=base if key=='Head' else product(base,rgb,'Dyed base',-708,491)
            rgb=product(rgb,masks.outputs[0],'Cavity shading',-320,422)
            if key=='Head':
                link(mul(masks.outputs[2],.13,'Living skin',24,-112),bs.inputs['Subsurface Weight'])
                bs.inputs['Subsurface Scale'].default_value=.108
            if key=='Twill':
                bs.inputs['Sheen Weight'].default_value=.24
                bs.inputs['Sheen Roughness'].default_value=.67
                link(rgb,bs.inputs['Sheen Tint'])
            if key in ('Leather','Brass'):link(masks.outputs[2],bs.inputs['Metallic'])
    elif key=='Iris':
        atlas=(FITTING if SIENNA else ART)/'StromaBase.png'
        assert sha(atlas)==json.loads(((FITTING if SIENNA else ART)/'Stroma.json').read_text())['StromaBase.png']
        n=node('TexImage','Iris stroma',-970,410)
        n.image=bpy.data.images.load(str(atlas),check_existing=True)
        n.image.filepath=bpy.path.relpath(str(atlas))
        n.image.colorspace_settings.name='sRGB'
        tint=iris_pigment(ed)
        rgb=product(n.outputs['Color'],tint,'Iris pigment',-390,411)
        bs.inputs['Roughness'].default_value=.32
    elif key=='VeyFace':
        tint=(1.04,1.19,1.18) if ed=='Brine' else (1.06,1.32,1.30)
        rgb=product(rgb,tint,'Undertone',-417,470)
        bs.inputs['Roughness'].default_value=.565
    elif key=='Brass':
        bs.inputs['Roughness'].default_value=.305
        bs.inputs['Metallic'].default_value=.96
    elif key=='Thread':bs.inputs['Roughness'].default_value=.71
    else:raise ValueError(key)
    link(rgb,bs.inputs['Base Color'])

def curves(keys):
    strip=keys.animation_data.action.layers[0].strips[0]
    return {curve.data_path.split('"')[1]:curve for bag in strip.channelbags for curve in bag.fcurves if curve.data_path.startswith('key_blocks[')}
def sampled(ed,src):
    # Preserve every authored 60 Hz channel and add the unkeyed controls from the
    # same Fish take, sampled on the original game timeline (24 Hz, cue at 256).
    bpy.ops.wm.open_mainfile(filepath=str(src/'Dialogue.blend'),load_ui=False)
    obj=bpy.context.scene.objects['SK_Rigger_Groom']
    source=curves(obj.data.shape_keys)
    assert len(source)==38
    return {key:[c.evaluate(256.+n*.4) for n in range(181)] for key,c in source.items()}

def make(ed):
    src=R/'Previews/Livery'/ed
    out=OUT/ed
    out.mkdir(exist_ok=True,parents=True)
    values=sampled(ed,src)
    bpy.ops.wm.open_mainfile(filepath=str(src/'Performance.blend'),load_ui=False)
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=='ARMATURE' and 'pelvis' in o.data.bones)
    assert len(rig.data.bones)==64
    sc.frame_set(1)
    old=sc.objects['SK_Rigger_Groom'].data.shape_keys
    authored=curves(old)
    for k,c in authored.items():values[k]=[c.evaluate(t) for t in range(1,182)]
    print('AUTHORING',ed,len(authored),'authored plus',38-len(authored),'game tracks',flush=True)
    for name in ('SK_Rigger_Groom','SK_Rigger_Livery'):
        bpy.data.objects.remove(sc.objects[name],do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    rig.data.pose_position='REST'
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    if bpy.data.use_autopack:bpy.data.use_autopack=False
    panels=[('SK_Rigger_'+('Sienna' if SIENNA else 'Patina')+'Coat','Coat'),('SK_Rigger_PatinaThread','Thread')] if PATINA else [('SK_Rigger_LoomCoat','LoomCoat')]
    for name,meta in [(FACE,'Sculpt'),('SK_Fiber','Fiber')]+panels:
        path=(FABRIC if meta=='Thread' else FITTING if meta=='Coat' and SIENNA else H if meta in ('Sculpt','Coat') else ART)/ed
        record=json.loads((path/(meta+'.json')).read_text())
        assert sha(path/(name+'.fbx'))==record['sha256']
        if meta=='Sculpt':
            with bpy.data.libraries.load(str(path/'Sculpt.blend'),link=False) as (_,dst):dst.objects=[name]
            ob=dst.objects[0]
            sc.collection.objects.link(ob)
        else:
            bpy.ops.import_scene.fbx(filepath=str(path/(name+'.fbx')),use_anim=False,colors_type='SRGB')
            ob=sc.objects[name]
            imported=ob.parent
            assert max(abs(v) for row in ob.matrix_world-Matrix.Identity(4) for v in row)<.001
        assert len(ob.data.vertices)==record['vertices']
        ob.parent=rig
        for mod in ob.modifiers:
            if mod.type=='ARMATURE':mod.object=rig
        ob.hide_viewport=False;ob.hide_render=False;ob.hide_set(False)
        if meta!='Sculpt':bpy.data.objects.remove(imported,do_unlink=True)
        for mat in ob.data.materials:
            k=mat.name.split('.')[0]
            if k in ('Sclera','Cornea'):continue
            set_surface(mat,ob,k,ed)
        if meta=='Sculpt':
            keys=ob.data.shape_keys
            keys.animation_data_clear()
            for k,track in values.items():
                key=keys.key_blocks[k]
                for t,val in enumerate(track,1):
                    key.value=val;key.keyframe_insert(data_path='value',frame=t,group=k)
            assert len(curves(keys))==38
    rig.data.pose_position='POSE'
    rig.hide_set(True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    sc.frame_set(21 if ed=='Brine' else 42)
    cam=sc.camera
    cam.data.ortho_scale=91.
    cam.rotation_euler=(Vector((0,-5,143.5))-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x=1216;sc.render.resolution_y=1216
    sc.render.resolution_percentage=100
    sc.cycles.samples=10;sc.cycles.device='CPU'
    sc.render.threads_mode='FIXED';sc.render.threads=3
    sc.cycles.max_bounces=5;sc.cycles.transparent_max_bounces=22
    sc.render.filepath=str(out/'Studio.png')
    bpy.context.view_layer.objects.active=sc.objects[FACE]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Studio.blend'),compress=True,relative_remap=True)
    return values

def verify(ed,reference=None,render=False):
    out=OUT/ed
    bpy.ops.wm.open_mainfile(filepath=str(out/'Studio.blend'),load_ui=False)
    sc=bpy.context.scene
    rigs=[o for o in sc.objects if o.type=='ARMATURE' and 'pelvis' in o.data.bones]
    assert len(rigs)==1 and len(rigs[0].data.bones)==64
    rig=rigs[0]
    assert rig.animation_data.action.name.startswith('A_Rigger_Signal')
    assert sc.sequence_editor.strips['Fish Audio / '+ed].sound.packed_file
    assert sc.frame_start==1 and sc.frame_end==181 and sc.render.fps==60
    found=set()
    layers=['SK_Rigger_'+('Sienna' if SIENNA else 'Patina')+'Coat','SK_Rigger_PatinaThread'] if PATINA else ['SK_Rigger_LoomCoat']
    for name in [FACE,'SK_Fiber','SK_Rigger_Legs','SK_Rigger_Mantle']+layers:
        ob=sc.objects[name]
        assert not ob.hide_render and ob.parent==rig and any(m.type=='ARMATURE' and m.object==rig for m in ob.modifiers)
        for mat in ob.data.materials:
            for n in mat.node_tree.nodes:
                if n.type!='TEX_IMAGE' or not n.image:continue
                im=n.image
                p=Path(bpy.path.abspath(im.filepath)).resolve()
                if p not in set(images(ed)):continue
                assert not im.packed_file and im.filepath.startswith('//') and p.exists(),(im.filepath,p)
                assert tuple(im.size)==(4096,4096)
                assert im.colorspace_settings.name==('sRGB' if p.stem.endswith('Base') else 'Non-Color')
                found.add(p)
    assert found==set(images(ed)),set(images(ed))-found
    face=sc.objects[FACE]
    meta=json.loads((H/ed/'Sculpt.json').read_text())
    assert len(face.data.vertices)==meta['vertices'] and meta['lash']['vertices']>0
    iris=next(m for m in face.data.materials if m.name.split('.')[0]=='Iris')
    iris_tint=iris.node_tree.nodes['Iris pigment'].inputs[2].default_value[:3]
    assert all(abs(a-b)<1e-5 for a,b in zip(iris_tint,iris_pigment(ed)))
    c=curves(face.data.shape_keys)
    assert len(c)==38 and all(len(a.keyframe_points)==181 for a in c.values())
    if reference:
        for key,track in reference.items():assert max(abs(c[key].evaluate(n)-v) for n,v in enumerate(track,1))<.0001,key
    samples=[]
    for t in (1,15,23,43,65,86,115,155,181):
        sc.frame_set(t)
        samples.append((rig.pose.bones['hand_R' if ed=='Brine' else 'hand_L'].head.z,c['Jaw'].evaluate(t)))
    assert max(s[0] for s in samples)>125 and max(s[1] for s in samples)>.25
    sc.frame_set(21 if ed=='Brine' else 42)
    print('STUDIO PASS',ed,len(found),'maps',len(c),'facial curves',flush=True)
    if render:
        sc.render.filepath=str(out/'Studio.png')
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    assert args[0] in ('Brine','Marl')
    ed=args[0]
    verify(ed,None if '--check' in args else make(ed),'--render' in args)
