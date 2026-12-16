from pathlib import Path
import numpy as np
import bpy,sys,json,hashlib
from mathutils import Vector as V
from math import sin,cos,pi
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
def run(ed):
 man=ed=='Brine'
 d=R/'Art/Player/Loom'/ed
 d.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.open_mainfile(filepath=str(R/'Previews/Livery'/ed/'Groom.blend'),load_ui=False)
 face=bpy.data.objects['SK_Rigger_Groom']
 mesh=face.data
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 keys=mesh.shape_keys.key_blocks
 def get(k):
    p=np.empty((len(k.data),3),'f')
    k.data.foreach_get('co',p.ravel())
    return p
 p=get(keys[0])
 x,y,z=p.T
 import bmesh,random
 from mathutils.bvhtree import BVHTree
 from mathutils.geometry import barycentric_transform
 from collections import Counter
 # Keep the same depth and scale at the neck seam. Calibrate width to the
 # orthographic reference with smoothly varying fields shared by every layer.
 width=1.+(.071 if man else .048)*np.exp(-((z-163)/6.15)**2)
 height=1.-(.084 if man else .083)*np.exp(-((z-164)/11)**4)
 # Shorten the crown above the forehead and correct the long lower third.
 move=np.clip((z-149)/5.,0,1)
 move*=move*(3.-2.*move)
 dz=((165.4-z)*(1.-height)-.068*np.maximum(z-170,0))*move
 # Restore the full lower cheek and take the point off the bridge of the nose.
 dy=(.32 if man else .135)*np.exp(-((z-161.6)/2.25)**2-(x/1.16)**2)-.16*np.exp(-((z-161.9)/2.4)**2-((abs(x)-3.66)/1.64)**2)
 offset=np.column_stack((x*(width-1),dy*np.clip((-y-5.)*.35,0,1),dz))
 # Preserve round orbital surfaces, including the lids and the corneal cap.
 ex,ez=(2.74,165.53) if man else (3.03,165.25)
 blend=np.clip((1.74-np.sqrt(((abs(x)-ex)/1.31)**2+((z-ez)/.93)**2))/.72,0,1)*np.clip((-y-3.)*.8,0,1)
 offset=offset*(1-blend[:,None])+np.column_stack((np.sign(x)*(.168 if man else .126),0*x,0*x))*blend[:,None]
 # Bind rigid beard strips to the local moving jaw. Reuse one displacement
 # per strip to avoid compressing the taper or changing the card UVs.
 bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table()
 shell=[tuple(v.index for v in f.verts) for f in bm.faces if f.material_index==0]
 tree=BVHTree.FromPolygons(p,shell,all_triangles=True)
 verts=list(bm.verts)
 cl=bm.verts.layers.float_color['Base']
 bone=bm.verts.layers.deform.active
 head=face.vertex_groups['head'].index
 tex=bm.loops.layers.uv.active
 shapes=list(bm.verts.layers.shape.values())
 assert len(shapes)==len(keys)==39
 hair=json.loads((R/'Art/Player'/ed/'Groom.json').read_text())['hair']
 cnt=Counter()
 # The previous hand-painted eyelids still carry red from the old scan.
 # Feather the surrounding tissue to the reprojected cheek palette and
 # retain the darker tear line and individual lash roots.
 for v in verts:
    xx,yy,zz=v.co
    if yy>-5. or abs(abs(xx)-ex)>2.14 or abs(zz-ez)>1.32:continue
    if not v.link_faces or v.link_faces[0].material_index!=1:continue
    rgb=V(v[cl][:3])
    if rgb.x<.042:continue
    fall=min(1.,max(0.,(abs(zz-ez)-.31)*1.85))*.38+.22
    skin=V((.306,.134,.076) if man else (.42,.155,.098))
    rgb=rgb.lerp(skin,fall)
    v[cl]=(*rgb,1.)
    cnt['lid_tone']+=1
 if man:
    n=(hair['cards']['beard']+hair['cards']['jaw'])*10
    assert all(v.link_faces[0].material_index==5 for v in list(bm.verts)[-n:])
    for start in range(len(p)-n,len(p),10):
        pt,_,ix,dist=tree.find_nearest(V(p[start]))
        if dist>.87: continue
        a,b,c=[verts[i] for i in shell[ix]]
        for key in shapes[1:]:
            delta=barycentric_transform(pt,a.co,b.co,c.co,a[key],b[key],c[key])-pt
            if delta.length>.00001:
                for i in range(start,start+10):verts[i][key]=verts[i].co+delta
        cnt['reattached']+=1
 rand=random.Random(705 if man else 892)
 r=rand.uniform
 # Fine, pigmented fibres follow each source triangle through all expressions.
 def strand(kind,xx,zz,length,angle,diameter):
    pt,_,ix,dist=tree.ray_cast((xx,-26,zz),(0,1,0))
    if pt is None or pt.y>(-8.70 if kind=='chin' else -5):return
    a,b,c=[verts[i] for i in shell[ix]]
    delta=[barycentric_transform(pt,a.co,b.co,c.co,a[k],b[k],c[k])-pt for k in shapes]
    direction=V((cos(angle)*(1 if xx>0 else -1),0,sin(angle)))
    side=direction.cross(V((0,-1,0)))
    curl=r(-.17,.17)
    tone=r(.008,.036) if man else r(.012,.032)
    if man and r(0,1)<(.12 if kind in ('beard','chin') else .038):tone=r(.11,.28)
    prev=None
    for t in [0,.32,.69,1.]:
        q=pt+direction*(t*length)+side*(curl*t*t*length)
        tip,_,_,_=tree.ray_cast((q.x,-26,q.z),(0,1,0))
        if tip is not None:q.y+=max(-.14,min(.14,tip.y-pt.y))
        q.y+=.012-(.106 if kind=='chin' else .073)*sin(2.48*t)
        row=[]
        for sign in (-1,1):
            v=bm.verts.new(q+side*(sign*diameter*.5*(1-.92*t*t)))
            shade=tone*(.63+.37*t)
            v[cl]=(shade,shade*(.83 if man else .55),shade*.47,1.)
            v[bone][head]=1.
            for k,disp in zip(shapes,delta):v[k]=v.co+disp
            row.append((v,(.5+.47*sign,t)))
        if prev:
            for items in [(prev[0],prev[1],row[1]),(prev[0],row[1],row[0])]:
                f=bm.faces.new([i[0] for i in items]);f.material_index=1
                for loop,item in zip(f.loops,items):loop[tex].uv=item[1]
        prev=row
    cnt[kind]+=1
 for sign in (-1,1):
    for _ in range(370):
        a=r(0,1)
        xx=(.93+4.03*a) if man else (1.29+4.14*a)
        if man and sign>0 and abs(xx-3.73)<.094:continue
        zz=np.interp(a,[0,.29,.7,.86,1],[166.47,166.49,167.02,166.84,166.46] if man else [166.75,167.14,167.79,167.53,166.9])
        strand('brows',sign*xx,zz+r(-.27,.07)*(1-.6*a),r(.19,.48),1.055-1.51*a+r(-.24,.22),r(.011,.024))
    if man:
        for _ in range(315):
            xx=r(.1,2.84)
            strand('moustache',sign*xx,159.92-.111*xx*xx+r(-.26,.13),r(.25,.53),r(-1.2,-.56),r(.011,.022))
        for _ in range(1050):
            xx=r(.04,5.79)
            zz=r(153.71+.115*xx*xx,155.5+.147*xx*xx)
            if xx<2.15 and zz>155.4:continue
            strand('beard',sign*xx,zz,r(.19,.59),r(-2.12,-1.3),r(.012,.025))
 # Feather the bare strip underneath the small central beard patch. Use
 # overlapping short grey and brown filaments from intact skin on both sides
 # of the scan slit. Reject rays reaching the back of the head.
 if man:
    for _ in range(1420):
        xx=r(-1.93,1.93)
        zz=r(154.62,156.46)-abs(xx)*.066
        strand('chin',xx,zz,r(.31,.62),r(-2.02,-1.19)-.079*xx,r(.014,.028))
 bm.normal_update();bm.to_mesh(mesh);bm.free();mesh.update()
 mesh.color_attributes.active_color=mesh.color_attributes['Base']
 assert mesh.has_custom_normals
 original=get(keys[0])
 xy=original[len(p):]
 xx,yy,zz=xy.T
 scaled=np.column_stack((xx*(.071 if man else .048)*np.exp(-((zz-163)/6.15)**2),-.16*np.exp(-((zz-161.9)/2.4)**2-((abs(xx)-3.66)/1.64)**2),(165.4-zz)*(.084 if man else .083)*np.exp(-((zz-164)/11)**4)))
 offset=np.vstack((offset,scaled)).astype('f')
 for k in keys:
    k.data.foreach_set('co',(get(k)+offset).ravel())
 mesh.vertices.foreach_set('co',(original+offset).ravel())
 mesh.update()
 assert len(keys)==39
 for k in keys:k.value=0
 face.active_shape_key_index=0
 face.show_only_shape_key=False
 import loom_seal
 seal=loom_seal.install(face,rig,ed)
 keys=mesh.shape_keys.key_blocks
 face.name=mesh.name='SK_Rigger_Loom'
 bpy.ops.object.select_all(action='DESELECT')
 for obj in (face,rig):obj.hide_set(False);obj.hide_render=False;obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.context.view_layer.update()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(d/'Sculpt.blend'),compress=True)
 bpy.ops.export_scene.fbx(filepath=str(d/'SK_Rigger_Loom.fbx'),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
    add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
    prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
 report=dict(seal=seal,sha256=hashlib.sha256((d/'SK_Rigger_Loom.fbx').read_bytes()).hexdigest(),fibres=dict(cnt),vertices=len(mesh.vertices),triangles=len(mesh.polygons),shapes=list(keys.keys())[1:],slots=[m.name for m in mesh.materials])
 (d/'Sculpt.json').write_text(json.dumps(report,indent=2))
 print('SCULPT',ed,report,flush=True)
for ed in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Brine','Marl']):run(ed)
