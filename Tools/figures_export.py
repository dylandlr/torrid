"""Bring the local single-mesh GLBs into Blender and export indexed Unreal buffers."""
from pathlib import Path
import json,struct,sys,subprocess,os
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.deps'))
import bpy
import numpy as np
from principal_rig import tailor,groups
import imageio_ffmpeg
D=ROOT/'Art'/'Figures'
DEST=ROOT/'Content'/'Models'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
HEIGHTS={'Iona':1.75,'Mara':1.69,'Sef':1.82,'Mother':6.4,'Lemon':2.7,'Lion':1.2,'Keeper':2.65,'Heron':.78}

def read(p):
    data=p.read_bytes()
    count=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+count])
    binary=memoryview(data)[28+count:]
    def view(index):
        v=doc['bufferViews'][index]
        i=v.get('byteOffset',0)
        assert 'byteStride' not in v and v['buffer']==0
        return binary[i:i+v['byteLength']]
    def elements(index):
        a=doc['accessors'][index]
        ar=np.frombuffer(view(a['bufferView']),{5125:'<u4',5126:'<f4',5123:'<u2'}[a['componentType']],offset=a.get('byteOffset',0))
        return ar.reshape(a['count'],-1)
    part=doc['meshes'][0]['primitives'][0]
    attrs=part['attributes']
    assert len(doc['meshes'])==1 and part.get('mode',4)==4
    for index,slot in enumerate(['Color','ORM']):
        dst=D/(p.stem+slot+'.png')
        src=view(doc['images'][index]['bufferView'])
        if not dst.exists() or dst.stat().st_mtime<p.stat().st_mtime:
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-i','pipe:0','-frames:v','1','-y',str(dst)],input=bytes(src),check=True)
    return elements(attrs['POSITION']),elements(attrs['NORMAL']),elements(attrs['TEXCOORD_0']),elements(part['indices']).astype('<i4').reshape(-1,3)

# Orthographic registration measured in proof_faces.py pixels. Each tuple holds
# horizontal centres, scale, depth cutoff, and paired forehead-to-chin landmarks.
FACES={
 'Iona':(312,173,.53,106,[234,355,418,459,515],[99,158,186,208,243]),
 'Mara':(332,177,.535,96,[150,278,349,384,446],[62,133,163,189,227]),
 'Sef':(302,173,.49,42,[119,233,299,335,410],[67,124,154,175,211]),
 'Keeper':(303,172,.54,98,[292,375,449,482,523],[105,171,199,219,250])
}
# Tailoring grid from the paired 432 px orthographic garment proofs.
# Each line is (mesh y, plate y, seam x, plate centre x, half-width, width ratio).
CLOTH={
 'Iona':[(190,180,220,216,40,.90),(235,233,220,217,94,.93),(280,262,220,218,138,.94),(325,315,220,219,114,.93),(375,363,219,220,81,.91),(414,410,218,221,82,.98),(469,468,220,215,105,.91),(560,556,223,211,116,.94),(680,680,213,212,134,1)],
 'Mara':[(168,168,230,220,34,.95),(230,226,234,222,118,.95),(282,275,237,223,137,.95),(310,306,235,223,98,.96),(365,355,234,223,80,.97),(413,408,232,222,87,1),(485,477,227,220,111,1),(545,544,221,218,124,.99),(730,730,218,217,139,1)],
 'Sef':[(158,163,217,216,44,.94),(198,203,219,218,98,.96),(251,249,218,219,146,.99),(310,304,218,219,128,.96),(402,402,216,218,120,.99),(430,429,218,223,115,.97),(548,544,218,220,127,1),(653,650,211,213,124,.96)],
 'Keeper':[(194,180,217,216,45,.93),(248,235,217,216,105,.95),(293,278,216,215,148,.98),(340,334,216,215,170,.99),(395,400,218,215,179,.99),(455,455,217,216,174,1),(518,516,218,218,150,1),(629,617,217,215,146,.96),(780,761,215,215,140,.97)]
}
def portrait(name,mesh,graph,bsdf,bl,height,tri,smooth,binding):
    cx,rx,s,cut,ky,ry=FACES[name]
    x,d,z=bl.T*(3000/height)
    x=x+300-cx
    y=3000-z
    def fade(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    r=np.hypot(x/122,(y-(ky[0]+ky[-1])/2)/((ky[-1]-ky[0])*.59))
    mask=fade((1-r)/.31)*fade((-d-cut)/55)*fade((y-ky[0]+9)/44)*fade((ky[-1]+4-y)/29)
    uv=np.column_stack(((x*s+340+rx)/1024,np.interp(y,ky,ry)/1536)).astype('<f4')
    # Frontmost surface only. Retain the original atlas on backs, sleeve
    # silhouettes and beneath overhangs (jewel, cuffs, belts, folds).
    px,py=(x+cx)*.36+108,y*.36
    sy,dy,c0,c1,width,scale=np.array(CLOTH[name]).T
    ty,mx,tx,w,k=[np.interp(py,sy,q) for q in (dy,c0,c1,width,scale)]
    depth=-d*.36
    ix=np.clip(np.rint(px/5).astype(int),0,86)
    iy=np.clip(np.rint(py/5).astype(int),0,216)
    front=np.full((217,87),-1000.)
    np.maximum.at(front,(iy,ix),depth)
    weight=fade((py-sy[0])/52)*fade((sy[-1]-py)/90)*fade((w-abs(px-mx))/32)
    weight*=fade((-smooth[:,1]+.06)/.62)*fade((26+depth-front[iy,ix])/20)*fade((depth+8)/36)
    below=py>sy[0]
    uv[below,0]=((212+(tx+(px-mx)*k)/.72)/1024)[below]
    uv[below,1]=(ty/(.72*1536))[below]
    mask[below]=weight[below]*.94
    if name!='Keeper':mask[binding[0]:]=0
    np.column_stack((uv,mask)).astype('<f4').tofile(DEST/(name+'.face'))
    layer=mesh.uv_layers.new(name='Portrait')
    uv[:,1]=1-uv[:,1]
    layer.data.foreach_set('uv',uv[tri.ravel()].ravel())
    mesh.uv_layers.active_index=0
    mesh.uv_layers[0].active_render=True
    attr=mesh.attributes.new('Coverage','FLOAT','POINT')
    attr.data.foreach_set('value',mask.astype('f4'))
    def node(kind,x,y):
        a=graph.nodes.new('ShaderNode'+kind)
        a.location=(x,y)
        return a
    ref=node('TexImage',-760,720)
    ref.image=bpy.data.images.load(str(D/(name+'.png')))
    assert tuple(ref.image.size)==(1024,1536)
    ref.image.pack()
    uvmap=node('UVMap',-1080,720)
    uvmap.uv_map='Portrait'
    a=node('Attribute',-730,975)
    a.attribute_name='Coverage'
    mix=node('MixRGB',-310,580)
    link=graph.links.new
    link(uvmap.outputs[0],ref.inputs[0])
    link(a.outputs['Fac'],mix.inputs[0])
    link(bsdf.inputs[0].links[0].from_socket,mix.inputs[1])
    link(ref.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bsdf.inputs[0])

def model(name, height, loc):
    path=D/(name+'.glb')
    pos,norm,uv,tri=read(path)
    assert tri.min()>=0 and tri.max()<len(pos)
    assert all(np.isfinite(x).all() for x in [pos,norm,uv])
    origin=0.5*(pos.max(axis=0)+pos.min(axis=0))
    origin[1]=pos[:,1].min()
    scale=height/np.ptp(pos[:,1])
    v=(pos-origin)*scale
    # glTF +Z faces observer. In Blender this is -Y and in Unreal -X.
    bl=(v[:,[0,2,1]]*[1,-1,1]).astype('<f4')
    smooth=norm[:,[0,2,1]]*[1,-1,1]
    if name in FACES:
        bl,smooth,uv,tri,binding=tailor(name,bl,smooth,uv,tri)
    mesh=bpy.data.meshes.new(name)
    mesh.vertices.add(len(bl))
    mesh.vertices.foreach_set('co',bl.ravel())
    mesh.loops.add(tri.size)
    mesh.loops.foreach_set('vertex_index',tri.ravel())
    mesh.polygons.add(len(tri))
    mesh.polygons.foreach_set('loop_start',np.arange(0,tri.size,3,dtype=np.int32))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool))
    mesh.update(calc_edges=True)
    tex=mesh.uv_layers.new(name='Atlas')
    coords=uv[tri.ravel()]
    coords[:,1]=1-coords[:,1]
    tex.data.foreach_set('uv',coords.ravel())
    mesh.normals_split_custom_set_from_vertices(smooth.tolist())
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    graph=m.node_tree
    bsdf=graph.nodes.get('Principled BSDF')
    for j,slot in enumerate(['Color','ORM']):
        img=graph.nodes.new('ShaderNodeTexImage')
        img.location=(-740,310-j*375)
        img.image=bpy.data.images.load(str(D/(name+slot+'.png')))
        if not j: graph.links.new(img.outputs[0],bsdf.inputs['Base Color'])
        else:
            img.image.colorspace_settings.name='Non-Color'
            sep=graph.nodes.new('ShaderNodeSeparateColor')
            sep.location=(-345,-150)
            graph.links.new(img.outputs[0],sep.inputs[0])
            graph.links.new(sep.outputs[1],bsdf.inputs['Roughness'])
            graph.links.new(sep.outputs[2],bsdf.inputs['Metallic'])
        img.image.pack()
    if name in FACES: portrait(name,mesh,graph,bsdf,bl,height,tri,smooth,binding)
    mesh.materials.append(m)
    obj=bpy.data.objects.new(name,mesh)
    if name in FACES:groups(obj,binding)
    obj.location=loc
    bpy.context.collection.objects.link(obj)
    ue=np.column_stack((bl[:,[1,0,2]]*100,smooth[:,[1,0,2]],uv)).astype('<f4')
    with (DEST/(name+'.tide')).open('wb') as f:
        f.write(struct.pack('<4siif',b'FIG1',len(ue),tri.size,float(height*100)))
        f.write(ue.tobytes())
        f.write(tri.tobytes())
    print(name,len(ue),len(tri),'dimensions',np.ptp(bl,axis=0),flush=True)

x=0
for name,h in HEIGHTS.items():
    if (D/(name+'.glb')).exists():
        model(name,h,(x,0,0))
        x+=max(1.7,h*.8)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Art'/'Figures.blend'),compress=True)
