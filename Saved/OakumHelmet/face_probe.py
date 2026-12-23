"""Face landmarks on Oakum's OakumLeather head (evaluated at frame start), world cm. -> work/face.json"""
import bpy,json,sys
import numpy as np
from mathutils import Vector
s=bpy.context.scene
for k,v in (('Helmet',False),('Eye mask',False),('Long coat',True)):
    if k in s.keys():s[k]=v
s.frame_set(s.frame_start);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
def pts(o):
    e=o.evaluated_get(dg);me=e.to_mesh();n=len(me.vertices);co=np.empty(n*3);me.vertices.foreach_get('co',co);M=np.array(e.matrix_world);e.to_mesh_clear()
    return co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
head=bpy.data.objects['OC   /   Seed3D HD'];H=pts(head);r={}
lash=[o for o in bpy.data.objects if 'Lashes' in o.name][0];L=pts(lash)
z0,z1=L[:,2].min(),L[:,2].max();low=L[L[:,2]<z0+.55*(z1-z0)]
for side,m in (('R',low[:,0]<0),('L',low[:,0]>0)):        # +X is the wearer's left
    q=low[m];r['eye_'+side]=q.mean(0).round(2).tolist();r['eye_'+side+'_extent']=(q.max(0)-q.min(0)).round(2).tolist()
r['brow_top_z']=round(float(L[:,2].max()),2)
mid=H[np.abs(H[:,0])<.35];zs=np.arange(np.floor(mid[:,2].min()),np.ceil(mid[:,2].max())+.01,.25);prof=[]
for z in zs:
    sl=mid[np.abs(mid[:,2]-z)<.15]
    if len(sl):prof.append((float(z),float(sl[:,1].min())))
prof=np.array(prof);r['profile_front_y']=prof.round(2).tolist()
eyez=(r['eye_L'][2]+r['eye_R'][2])/2
below=prof[(prof[:,0]<eyez)&(prof[:,0]>eyez-16)]
i=np.argmin(below[:,1]);r['nose_tip']=[0,round(below[i,1],2),round(below[i,0],2)]
r['head_top_z']=round(float(H[:,2].max()),2);r['head_back_y']=round(float(H[:,1].max()),2)
lvl=H[np.abs(H[:,2]-eyez)<1.];r['head_width_at_eyes']=round(float(lvl[:,0].max()-lvl[:,0].min()),2)
r['head_bbox']=[H.min(0).round(2).tolist(),H.max(0).round(2).tolist()]
r['objects']={}
for o in s.objects:
    if o.type!='MESH':continue
    nm=o.name.lower()
    if any(k in nm for k in ('collar','neckline','nape','coat','hood','mantle','cushion','padded')):
        e=o.evaluated_get(dg)
        if e.hide_render:continue
        P=pts(o);r['objects'][o.name]=[[round(x,1) for x in P.min(0)],[round(x,1) for x in P.max(0)],[c.name for c in o.users_collection][:1]]
print('FACE',json.dumps(r))
json.dump(r,open(sys.argv[sys.argv.index('--')+1],'w'),indent=1)
