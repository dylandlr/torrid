"""python view.py K helmet(0/1) prefix cam:clip:frame ...   cam = az,el,size"""
import sys,pickle,os; sys.path.insert(0,'/root/w')
from lib import *; import numpy as np
NEW=not os.environ.get('OLDMASK')
def build(K,helm=False,gear=True,head=True):
    P=pickle.load(open(f'/root/w/'+('wear' if K=='esc' else 'tide')+f'_{K}.pkl','rb'))
    if K=='oakum':
        bpy.ops.wm.open_mainfile(filepath='/root/w/Oakum_head_fit_bare.blend'); s=bpy.context.scene
        for o in list(bpy.data.objects):
            if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o)
            elif 'elmet' in o.name: o.hide_render=not helm
        s.unit_settings.scale_length=1
    else:
        s=load('/root/w/Mara-Rigged.glb')
        for o in list(bpy.data.objects):
            if o.parent is None: o.matrix_world=(SQUARE if K=='nerys' else M.Matrix())@M.Matrix.Scale(100,4)@o.matrix_world
        for o in bpy.data.objects:
            if 'Icosphere' in o.name: o.hide_render=True
    s0=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='/root/w/'+('Mara-Escapement' if K=='esc' else 'Blacktide-v2')+'.glb')
    N=[o for o in bpy.data.objects if o not in s0]; mats={m.name.split('.0')[0]:m for o in N if o.type=='MESH' for m in o.data.materials if m and not(NEW and m.name.startswith('Blacktide |'))}
    for o in N: bpy.data.objects.remove(o)
    parts=dict(P['parts']); g=f'/root/w/gear_{K}.pkl'
    if not NEW: P=pickle.load(open(f'/root/w/old/tide_{K}.pkl','rb')); parts=dict(P['parts']); g=f'/root/w/old/gear_{K}.pkl'
    if gear and os.path.exists(g): parts.update(pickle.load(open(g,'rb'))['parts'])
    O={}
    for n,q in parts.items():
        if helm and q.get('bare'): continue
        me=bpy.data.meshes.new(n); me.from_pydata(q['co'].tolist(),[],[tuple(map(int,f)) for f in q['faces']]); names=list(dict.fromkeys(q['slot']))
        for x in names: me.materials.append(mats[x.split('.0')[0]] if x.split('.0')[0] in mats else mats.setdefault(x,extra(x,mats)))
        me.polygons.foreach_set('material_index',[names.index(x) for x in q['slot']])
        if 'uv' in q: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(q['uv'],'f').ravel())
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update()
        if len(q.get('sharp',())):
            ev=np.empty(len(me.edges)*2,'i4'); me.edges.foreach_get('vertices',ev); ev=np.sort(ev.reshape(-1,2),1); n_=len(me.vertices); sk=np.sort(q['sharp'],1); me.edges.foreach_set('use_edge_sharp',np.isin(ev[:,0]*n_+ev[:,1],sk[:,0]*n_+sk[:,1]))
        if 'n' in q: me.normals_split_custom_set(q['n'].tolist())
        o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); O[n]=o
    return s,P,parts,O
def extra(n,mats):
    if n.startswith('Blacktide |'):
        t='T_Blacktide' if 'Weathered' in n else 'T_BlacktideStrap'; m=bpy.data.materials.new(n); m.use_nodes=True; T=m.node_tree; b=T.nodes['Principled BSDF']; I={}
        for k in('B','N','ORM'): i=T.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f'/root/w/tex/{t}_{k}.png'); i.interpolation='Cubic'; I[k]=i; i.image.colorspace_settings.name='sRGB' if k=='B' else 'Non-Color'
        T.links.new(I['B'].outputs[0],b.inputs['Base Color']); s=T.nodes.new('ShaderNodeSeparateColor'); T.links.new(I['ORM'].outputs[0],s.inputs[0]); T.links.new(s.outputs[1],b.inputs['Roughness']); T.links.new(s.outputs[2],b.inputs['Metallic']); nm=T.nodes.new('ShaderNodeNormalMap'); nm.uv_map='UVMap'; T.links.new(I['N'].outputs[0],nm.inputs['Color']); T.links.new(nm.outputs[0],b.inputs['Normal']); return m
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; c,me,r={'Strap leather':((.026,.015,.010,1),0,.6),'Strap brass':((.62,.42,.17,1),1,.33),'Pad':((.05,.035,.028,1),0,.75),'Strap thread':((.35,.27,.16,1),0,.8)}[n]
    b.inputs['Base Color'].default_value=c; b.inputs['Metallic'].default_value=me; b.inputs['Roughness'].default_value=r
    if n!='Strap brass':
        t=m.node_tree; x=t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=9; x.inputs['Detail'].default_value=8; bu=t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.25; bu.inputs['Distance'].default_value=.04; g=t.nodes.new('ShaderNodeTexCoord'); t.links.new(g.outputs['Object'],x.inputs['Vector']); t.links.new(x.outputs['Fac'],bu.inputs['Height']); t.links.new(bu.outputs['Normal'],b.inputs['Normal'])
    return m
def pose(P,parts,O,clip,f):
    D,kv=P['frames'][clip][f]
    for n,o in O.items():
        q=parts[n]; src=q.get('follow',n)
        if src in D: o.matrix_world=M.Matrix(D[src].tolist())
        if q.get('keys'):
            c=q['co'].copy()
            for (k,v),w in zip(q['keys'].items(),kv[n]):
                if abs(w)>1e-4: c+=w*(v-q['co'])
            o.data.vertices.foreach_set('co',c.astype('f').ravel()); o.data.update()
def setup(s,K,smp=20):
    s.view_settings.view_transform='Khronos PBR Neutral'; s.view_settings.look='None'; s.view_settings.exposure=0; s.render.engine='CYCLES'; s.cycles.samples=smp; s.cycles.use_denoising=True; s.render.threads_mode='FIXED'; s.render.threads=2; s.render.image_settings.file_format='PNG'
    if K=='oakum':
        w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background'].inputs; b[0].default_value=(.55,.56,.58,1); b[1].default_value=.7
    light(M.Vector((0,0,90 if K=='oakum' else 80)),100)
if __name__=='__main__':
    K,helm,pre=sys.argv[1],sys.argv[2]=='1',sys.argv[3]; s,P,parts,O=build(K,helm); setup(s,K); C=M.Vector((0,-2,160.5 if K=='oakum' else 153))
    for i,a in enumerate(sys.argv[4:]):
        c,clip,f=a.split(':'); az,el,z=map(float,c.split(',')); f=int(f); f=len(P['frames'][clip])-1 if f<0 else f
        pose(P,parts,O,clip,f); shot(C,az,el,z,f'/root/w/o/{pre}{i}.png',(620,620))
