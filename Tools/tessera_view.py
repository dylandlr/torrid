"""Review the fitted and returned gauge in matched light. Requires the Tessera bake.

TORRID_PALM=Thenar reviews the sleeve in Art/Tessera/Thenar and names its pictures TesseraThenar.
"""
from pathlib import Path
import bpy,os,json
from mathutils import Vector
R=Path(__file__).resolve().parents[1];D=R/'Art/Tessera'
palm=os.environ.get('TORRID_PALM','Nacre')
assert palm in ('Nacre','Thenar')
fit,series=(D/'Thenar','TesseraThenar') if palm=='Thenar' else (D,'Tessera')
out=R/'Saved/Studio/frames/Blender';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(fit/'Tailor.blend'),load_ui=False,use_scripts=False)
S=bpy.context.scene;rig=bpy.data.objects['Armature'];rig.data.pose_position='REST'
obj=bpy.data.objects['SK_Tessera']
for o in S.objects:o.hide_render=o not in (rig,obj)
for i,m in enumerate(obj.data.materials):
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    def make(tag):return tree.nodes.new('ShaderNode'+tag)
    def link(a,b):tree.links.new(a,b)
    if i==5:
        attr=make('VertexColor');attr.layer_name='Base'
        link(attr.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value=.35;bs.inputs['Roughness'].default_value=.28
        continue
    stem=['Braid','Grain','Alloy','Weft','Cistern'][i]
    def tile(s):
        t=make('TexImage')
        name=stem+s+'.png'
        path=(D if i in (0,4) else R/'Art/Player/Patina')/name
        if i in (1,2,3) and not path.is_file():
            path=R/'Saved/ImportReview/Textures/Workshop/Player/Patina/Shared'/name
        t.image=bpy.data.images.load(str(path))
        if s!='Base':t.image.colorspace_settings.name='Non-Color'
        return t.outputs[0]
    color=tile('Base')
    if i in (1,2,3):
        attr=make('VertexColor');attr.layer_name='Base'
        tint=make('MixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
        link(color,tint.inputs[1]);link(attr.outputs[0],tint.inputs[2]);color=tint.outputs[0]
    link(color,bs.inputs['Base Color'])
    split=make('SeparateColor');link(tile('Masks'),split.inputs[0])
    link(split.outputs[1],bs.inputs['Roughness'])
    if i!=3:link(split.outputs[2],bs.inputs['Metallic'])
    inv=make('SeparateColor');link(tile('Normal'),inv.inputs[0])
    green=make('Math');green.operation='SUBTRACT';green.inputs[0].default_value=1;link(inv.outputs[1],green.inputs[1])
    combine=make('CombineColor')
    for k,src in enumerate([inv.outputs[0],green.outputs[0],inv.outputs[2]]):link(src,combine.inputs[k])
    norm=make('NormalMap');link(combine.outputs[0],norm.inputs['Color']);link(norm.outputs[0],bs.inputs['Normal'])
returned=os.getenv('TESSERA_RETURN')=='1'
if returned:
    path=R/f'Saved/ImportReview/Workshop__Tessera__SK_{series}.fbx'
    bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False,use_anim=False)
    copy,=[o for o in bpy.context.selected_objects if o.type=='MESH']
    copy.data.color_attributes[0].name='Base'
    # Clearing slots resets every polygon to slot zero. Replace them in place.
    from collections import Counter
    def assignments(o):
        return Counter(o.data.materials[p.material_index].name for p in o.data.loop_triangles)
    print('RETURN MATERIALS',list(copy.data.materials.keys()),assignments(obj),flush=True)
    assert len(copy.data.materials)==len(obj.data.materials)
    for i,m in enumerate(list(copy.data.materials)):
        name=m.name.split('.')[0]
        assert name in obj.data.materials,name
        copy.data.materials[i]=obj.data.materials[name]
    assert assignments(copy)==assignments(obj),assignments(copy)
    obj.hide_render=True;obj=copy
def attach(data):
    a=bpy.data.objects.new(data.name,data);S.collection.objects.link(a);return a
def aim(a,pt,delta):
    a.location=pt+Vector(delta);a.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
target=Vector((-18,25.9,-36))
cam=attach(bpy.data.cameras.new('Workshop'));S.camera=cam
cam.data.lens=56;cam.data.clip_start=.02
for i,(d,size,w,color) in enumerate([((-9,-4,14),10,8100,(1,.86,.70)),((10,11,3),8,6100,(.8,.9,1)),((5,-8,7),5,2900,(1,.69,.46))]):
    light=attach(bpy.data.lights.new('Key'+str(i),'AREA'))
    light.data.size=size;light.data.energy=w;light.data.color=color;aim(light,target,d)
S.world=bpy.data.worlds.new('Slate');S.world.color=(.052,.061,.077)
S.render.engine='CYCLES';S.cycles.samples=9;S.cycles.use_denoising=True
S.render.use_sequencer=False;S.render.use_compositing=False;S.view_settings.view_transform='AgX';S.view_settings.look='None'
S.render.resolution_x=1040;S.render.resolution_y=780;S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
for label,step,pt,delta in [('Center',6,target,(1,-6,14)),('Low',1,target,(8,-8,10)),('High',11,target-Vector((0,4,1)),(-7,-12,18))]:
    if returned and step!=6:continue
    if not returned:
        for key in list(obj.data.shape_keys.key_blocks)[1:]:key.value=float(key.name=='Pace%02d'%step)
    aim(cam,pt,delta)
    S.render.filepath=str(out/(series+('Return' if returned else label)+'.png'))
    bpy.ops.render.render(write_still=True)
