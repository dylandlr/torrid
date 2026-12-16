for i,m in enumerate(obj.data.materials):
    i=2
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
        t.image=bpy.data.images.load(str(path),check_existing=True)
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
    if m.name.endswith('Pointer'):bs.inputs['Metallic'].default_value=.34
    else:link(split.outputs[2],bs.inputs['Metallic'])
    inv=make('SeparateColor');link(tile('Normal'),inv.inputs[0])
    green=make('Math');green.operation='SUBTRACT';green.inputs[0].default_value=1;link(inv.outputs[1],green.inputs[1])
    combine=make('CombineColor')
    for k,src in enumerate([inv.outputs[0],green.outputs[0],inv.outputs[2]]):link(src,combine.inputs[k])
    norm=make('NormalMap');link(combine.outputs[0],norm.inputs['Color']);link(norm.outputs[0],bs.inputs['Normal'])

def aim(a,pt,delta):
    a.location=pt+V(delta);a.rotation_euler=(-V(delta)).to_track_quat('-Z','Y').to_euler()
target=V((2,0,16))
cam=attach(bpy.data.cameras.new('Workshop'));S.camera=cam
cam.data.lens=54;cam.data.clip_start=.03
for i,(d,size,w,c) in enumerate([((27,-38,61),49,86500,(1,.78,.58)),((-35,36,27),33,129000,(.43,.78,1)),((32,46,12),39,85000,(1,.6,.33)),((-39,-38,7),48,36000,(.58,.74,1))]):
    l=attach(bpy.data.lights.new('Softbox'+str(i),'AREA'))
    l.data.size=size;l.data.energy=w;l.data.color=c;aim(l,target,d)
S.world=bpy.data.worlds.new('Slate');S.world.color=(.13,.159,.19)
S.render.engine='CYCLES';S.cycles.samples=6;S.cycles.use_denoising=True
S.view_settings.view_transform='AgX';S.view_settings.look='None'
S.render.resolution_x=1056;S.render.resolution_y=720;S.render.resolution_percentage=100
S.render.image_settings.file_format='PNG'
returned='--return' in sys.argv
if returned:
    bpy.ops.import_scene.fbx(filepath=str(R/'Saved/ImportReview/Workshop__Carillon__SK_Carillon.fbx'),use_image_search=False,use_anim=False)
    copy,=[o for o in bpy.context.selected_objects if o.type=='MESH']
    copy.data.color_attributes[0].name='Base'
    for i,mat in enumerate(list(copy.data.materials)):
        copy.data.materials[i]=obj.data.materials[mat.name.split('.')[0]]
    obj.hide_render=True
def snap(s,f,delta):
    S.frame_set(f);aim(cam,target,delta)
    S.render.filepath=str(out/('Carillon'+s+'.png'))
    bpy.ops.render.render(write_still=True)
if '--export' in sys.argv:bpy.ops.wm.save_as_mainfile(filepath=str(D/'Ringer.blend'),compress=True)
snap('Return' if returned else 'Rest' if '--export' in sys.argv else 'First',1,(43,-92,24))
if not returned:
    snap('Rising' if '--export' in sys.argv else 'Trial',62,(30,-109,28))
    if '--export' in sys.argv:snap('Impact',91,(-5,108,22))
