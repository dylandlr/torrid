"""Fit the complete Ochre head. Preserve the source bind and materials."""
from pathlib import Path
import sys,bpy,hashlib,json,importlib
R=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(R/'Tools'))
import numpy as np
fit=Path(__file__).resolve().parent
sys.path[:0]=[str(fit.parent/'Crown'),str(fit.parent/'Seam')]
import importlib.util
sys.dont_write_bytecode=True
opt=json.loads((fit/'dusk.json').read_text())
def connect(tree,node,i,val):
    if isinstance(val,bpy.types.NodeSocket):tree.links.new(val,node.inputs[i])
    else:node.inputs[i].default_value=val

def calc(tree,a,b,op='MULTIPLY',vec=True,clip=False):
    n=tree.nodes.new('ShaderNodeVectorMath' if vec else 'ShaderNodeMath')
    n.operation=op
    connect(tree,n,0,a);connect(tree,n,1,b)
    if not vec:n.use_clamp=clip
    return n.outputs[0]

def materials(face,ed,variant):
    iris=opt[ed];white=opt['white'+ed]
    clear=variant=='03_Clear'
    m=face.data
    t=m.materials['Iris'].node_tree
    tex=t.nodes.get('Iris stroma')
    tex.image=bpy.data.images.load(str(R/'Art/Player/Sienna/StromaBase.png'),check_existing=True)
    assert tex.image.size[:]==(4096,4096) and tex.image.colorspace_settings.name=='sRGB'
    bs=t.nodes['Iris']
    base=calc(t,tex.outputs['Color'],iris)
    # Match the existing Umber bright-pigment shoulder.
    den=calc(t,calc(t,base,(.39,)*3),(1.,)*3,'ADD')
    rgb=calc(t,base,den,'DIVIDE')
    ch=t.nodes.new('ShaderNodeSeparateXYZ')
    connect(t,ch,0,tex.outputs['Color'])
    tissue=calc(t,ch.outputs[0],6.2,vec=False,clip=True)
    if variant!='01_Control':
        # Taper the pigment near the pupil and outer ring.
        if clear:
            # Protect the dark pupil only. Keep the dim lower iris legible and
            # temper the copper in the original Sienna texture.
            gate=calc(t,ch.outputs[0],28.,vec=False,clip=True)
            g=calc(t,calc(t,gate,.48,vec=False),.52,'ADD',vec=False)
            desat=t.nodes.new('ShaderNodeVectorMath')
            desat.operation='DOT_PRODUCT'
            connect(t,desat,0,rgb);connect(t,desat,1,(.2126,.7152,.0722))
            desat_amt=opt['gray'+ed]
            rgb=calc(t,calc(t,rgb,(1.-desat_amt,)*3),calc(t,desat.outputs['Value'],desat_amt,vec=False),'ADD')
        else:g=calc(t,calc(t,tissue,.47,vec=False),.53,'ADD',vec=False)
        rgb=calc(t,rgb,g)
    uv=t.nodes.new('ShaderNodeTexCoord').outputs['UV']
    shift=calc(t,uv,(.5,.5,0.),'SUBTRACT')
    dot=t.nodes.new('ShaderNodeVectorMath')
    dot.operation='DOT_PRODUCT'
    connect(t,dot,0,shift);connect(t,dot,1,shift)
    outer=calc(t,calc(t,dot.outputs['Value'],.122,'SUBTRACT',vec=False),10.1,vec=False,clip=True)
    rim=calc(t,calc(t,outer,opt['edge']-1.,vec=False),1.,'ADD',vec=False)
    connect(t,bs,'Base Color',calc(t,rgb,rim))
    tex.image.pack()
    # Consolidate unused prior pigment image before writing the new archive.
    for im in list(bpy.data.images):
        if im.users==0 and im.name.startswith('StromaBase'):bpy.data.images.remove(im)
    inner=calc(t,calc(t,dot.outputs['Value'],.029,'SUBTRACT',vec=False),42.,vec=False,clip=True)
    tissue=calc(t,tissue,inner,vec=False)
    for name,lo,hi in [('Roughness',.70,.42),('Specular IOR Level',.009 if clear else .024,.044 if clear else .115)]:
        val=calc(t,calc(t,tissue,hi-lo,vec=False),lo,'ADD',vec=False)
        connect(t,bs,name,val)
    t=m.materials['Sclera'].node_tree
    tex=t.nodes['Image Texture']
    assert tex.image.size[:]==(4096,4096)
    bs=t.nodes['Principled BSDF']
    connect(t,bs,'Base Color',calc(t,tex.outputs['Color'],white))
    connect(t,bs,'Specular IOR Level',.235)
    connect(t,bs,'Roughness',.275)
    t=m.materials['Cornea'].node_tree
    film=t.nodes['Mix Shader']
    # Corneal front shell only. No refractive back surface and no baked lights.
    fr=t.nodes.new('ShaderNodeFresnel')
    f0=opt['f0']
    ior=(1.+f0**.5)/(1.-f0**.5)
    connect(t,fr,'IOR',ior)
    glint=t.nodes.new('ShaderNodeBsdfAnisotropic')
    connect(t,glint,'Roughness',opt['film'])
    connect(t,film,0,fr.outputs['Fac'])
    connect(t,film,2,glint.outputs[0])


def run(ed):
 src=R/'Art/Player/Studio'/ed
 d=fit/'Seal'/ed; d.mkdir(parents=True,exist_ok=True)
 prior=json.loads((src/'Sculpt.json').read_text())
 bpy.ops.wm.open_mainfile(filepath=str(src/'Sculpt.blend'),load_ui=False)
 face=bpy.data.objects['SK_Rigger_Ochre'];rig=face.parent;mesh=face.data
 def read(s):
    arr=np.empty((len(s.data),3),dtype='f')
    s.data.foreach_get('co',arr.ravel())
    return arr
 orig=[read(s) for s in mesh.shape_keys.key_blocks]
 assert len(orig)==39 and len(rig.data.bones)==64
 study=fit.parent/'LidMotion/study.py'
 spec=importlib.util.spec_from_file_location('review_'+ed,study)
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 def weights():
    h=hashlib.sha256()
    import struct
    for v in face.data.vertices:
        for g in v.groups:h.update(struct.pack('<iif',v.index,g.group,g.weight))
    return h.hexdigest()
 before=weights()
 results={'fit':mod.fit(face,rig,ed),'weights':before,'study_sha256':hashlib.sha256(study.read_bytes()).hexdigest()}
 assert weights()==before
 materials(face,ed,'03_Clear')
 mesh=face.data
 delta=read(mesh.shape_keys.key_blocks[0])-orig[0]
 shifts={k.name:read(k)-p for k,p in zip(mesh.shape_keys.key_blocks,orig)}
 changed={name:float(np.abs(x).max()) for name,x in shifts.items() if np.any(x)}
 assert set(changed)=={'LidL','LidR'} ,changed
 # Differentiate lash tip travel (up to 1.5 mm) from the actual lid bevel contact.
 for k in changed:
    length=np.linalg.norm(shifts[k],axis=1)
    assert abs(float(length.max())*10-results['fit'][k]['max_mm'])<.0002
    assert length.max()<=.15 and .032<results['fit'][k]['center_overlap_mm']*.1<.045
    assert np.sum(length>0)==results['fit'][k]['vertices']
 results['lid_peak_cm']=changed
 error=max(float(np.abs(x).max()) for k,x in shifts.items() if k not in changed)
 assert error<.00003,error
 assert len(mesh.vertices)==prior['vertices'] and len(mesh.polygons)==prior['triangles']
 results['morph_error_cm']=error
 results['modified_points']=int(np.any((shifts['LidL']!=0)|(shifts['LidR']!=0),axis=1).sum())
 results['original_sha256']=prior['sha256']
 mesh.color_attributes.active_color=mesh.color_attributes['Base']
 keys=mesh.shape_keys.key_blocks
 assert list(keys.keys())[1:]==prior['shapes']
 assert mesh.has_custom_normals
 assert set(m.name for m in mesh.materials)==set(prior['slots'])
 bpy.ops.object.select_all(action='DESELECT')
 for obj in (face,rig):obj.hide_set(False);obj.hide_render=False;obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Ochre.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(study=results,sha256=hashlib.sha256((d/'SK_Rigger_Ochre.fbx').read_bytes()).hexdigest(),vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
 (d/'Sculpt.json').write_text(json.dumps(report,indent=2,default=str))
 for p in ('Sculpt.blend','SK_Rigger_Ochre.fbx'):
    import subprocess
    subprocess.run(['python','-B',str(R/'Tools/studio.py'),'event','Export',ed+' / '+p,'64 bones, 38 expressions and unchanged skin weights. '+str(results['modified_points'])+' points moved.',str(d/p)],check=True)
 print('SCULPT',ed,results,flush=True)
for ed in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):run(ed)
