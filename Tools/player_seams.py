"""Dress a player edition's cut garments with a separate skinned seam layer: stitches and welts.

Blender 5.3 -b --factory-startup --disable-autoexec --python-exit-code 1 -P Tools/player_seams.py
Reads TORRID_PLAYER. Runs after player_retile.py, before import. The garments are not changed.

Every open panel edge of the coat, trousers, belt tabs and knee guards is a sewn border in the
pattern. Along each border a welt cord runs 1.5 mm above the cloth and a row of back-stitches
sits on the cord at 18 mm pitch. Thread colour follows the panel's dye row (bone thread on the
dark coat, dark thread on the leather). Weights are copied from the nearest garment vertex so
the layer deforms with its panel. Exports SK_Rigger_Seams.fbx (slot Thread) with its own
manifest Seams.json (import_seams.py), so a verified edition keeps its receipt; the runtime adds the layer when present.
"""
from pathlib import Path
from math import tau,sin,cos
import bpy,bmesh,json,hashlib,os,re,sys
import numpy as np
from mathutils import Vector as V
from mathutils.kdtree import KDTree
R=Path(__file__).resolve().parents[1]
edition=os.getenv('TORRID_PLAYER','Rigger')
assert re.fullmatch('[A-Za-z][A-Za-z0-9_]{1,31}',edition)
D=R/'Art/Player'/edition
body=json.loads((D/'Body.json').read_text())
GARMENTS=('Coat','Legs','Belt','Trim')
PITCH=1.8;WELT=.11;STITCH=.07;LIFT=.15;MIN_LOOP=14.;WELT_STEP=1.1
BONE=(.62,.435,.222);DARK=(.09,.06,.045)
bpy.ops.wm.open_mainfile(filepath=str(D/'Rigger.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
S=bpy.context.scene;rig=bpy.data.objects['Armature'];A=rig.data
A.pose_position='REST';bpy.context.view_layer.update()
xyz=[];faces=[];rgb=[];weights=[]
def vert(p,w,c):
    xyz.append(tuple(p));weights.append(w);rgb.append((*c,1.));return len(xyz)-1
def tube(points,normals,r,w,c,n=6,closed=False):
    rings=[]
    for k,(p,nrm) in enumerate(zip(points,normals)):
        d=(points[min(k+1,len(points)-1)]-points[max(k-1,0)]);d=d.normalized() if d.length>1e-6 else V((0,0,1))
        side=d.cross(nrm);side=side.normalized() if side.length>1e-6 else V((1,0,0));up=side.cross(d).normalized()
        rings.append([vert(p+side*(r*cos(tau*i/n))+up*(r*sin(tau*i/n)),w[k],c[k]) for i in range(n)])
    for a,b in zip(rings,rings[1:]):
        for i in range(n):faces.append((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    if closed and len(rings)>2:
        a,b=rings[-1],rings[0]
        for i in range(n):faces.append((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
report={'pitch_cm':PITCH,'garments':{}}
for key in GARMENTS:
    obj=S.objects.get('SK_Rigger_'+key)
    if obj is None:continue
    mesh=obj.data
    bm=bmesh.new();bm.from_mesh(mesh);bm.verts.ensure_lookup_table();bm.edges.ensure_lookup_table()
    # Dye row per vertex from the Atlas v, for thread colour.
    uv=bm.loops.layers.uv['Atlas']
    row=np.zeros(len(bm.verts),'f');cnt=np.zeros(len(bm.verts),'f')
    for f in bm.faces:
        for l in f.loops:row[l.vert.index]+=np.floor((1-l[uv].uv.y)*8);cnt[l.vert.index]+=1
    row=np.round(row/np.maximum(cnt,1)).astype('i')
    # Garment weights by vertex for copying.
    groups=[g.name for g in obj.vertex_groups]
    def weight_of(vi):
        return {groups[g.group]:g.weight for g in mesh.vertices[vi].groups if g.weight>1e-5}
    kd=KDTree(len(mesh.vertices))
    for v in mesh.vertices:kd.insert(v.co,v.index)
    kd.balance()
    border=[e for e in bm.edges if e.is_boundary and e.calc_length()>.05]
    # Walk boundary loops.
    seen=set();loops=[]
    adj={}
    for e in border:
        for v in e.verts:adj.setdefault(v.index,[]).append(e)
    for e in border:
        if e.index in seen:continue
        chain=[e.verts[0].index,e.verts[1].index];seen.add(e.index)
        for end in (1,0):
            while True:
                vi=chain[-1] if end else chain[0]
                nxt=[x for x in adj.get(vi,[]) if x.index not in seen]
                if not nxt:break
                x=nxt[0];seen.add(x.index)
                other=x.verts[0].index if x.verts[1].index==vi else x.verts[1].index
                if end:chain.append(other)
                else:chain.insert(0,other)
                if other==(chain[0] if end else chain[-1]):break
        if len(chain)>=3:loops.append(chain)
    stitches=0;welt_cm=0.
    for chain in loops:
        pts=[bm.verts[i].co.copy() for i in chain]
        nrm=[bm.verts[i].normal.copy() for i in chain]
        closed=chain[0]==chain[-1]
        if closed:pts=pts[:-1];nrm=nrm[:-1];chain=chain[:-1]
        if len(pts)<3:continue
        # Resample the border at a steady pitch.
        seg=[(pts[(k+1)%len(pts)]-pts[k]).length for k in range(len(pts)-(0 if closed else 1))]
        total=sum(seg)
        # Rivet rims, stud bases and trim ends are open edges too; only sewn borders are long.
        if total<MIN_LOOP:continue
        welt_cm+=total
        cols=[(BONE if row[i] in (0,1,2,6,7) else DARK) for i in chain]
        wts=[weight_of(i) for i in chain]
        # Resample the welt cord at a steady step so a dense border does not cost a ring per vertex.
        cord=[];cordn=[];cordw=[];cordc=[]
        acc=0.;k=0;t=0.
        while t<=total-1e-6:
            while k<len(seg)-1 and acc+seg[k]<t:acc+=seg[k];k+=1
            f=(t-acc)/max(seg[k],1e-6)
            a=pts[k];b=pts[(k+1)%len(pts)];n=nrm[k].lerp(nrm[(k+1)%len(nrm)],f).normalized()
            cord.append(a.lerp(b,f)+n*LIFT);cordn.append(n);cordw.append(wts[k]);cordc.append(cols[k])
            t+=WELT_STEP
        tube(cord,cordn,WELT,cordw,cordc,4,closed)
        # Back-stitches: short bars crossing the cord at the pitch.
        dist=0.;k=0
        steps=int(total/PITCH)
        for m in range(steps):
            target=m*PITCH+PITCH*.5
            while k<len(seg)-1 and dist+seg[k]<target:dist+=seg[k];k+=1
            if k>=len(seg):break
            f=(target-dist)/max(seg[k],1e-6)
            a=pts[k];b=pts[(k+1)%len(pts)];p=a.lerp(b,f);n=nrm[k].lerp(nrm[(k+1)%len(nrm)],f).normalized()
            d=(b-a).normalized();side=d.cross(n).normalized()
            w=wts[k];c=cols[k]
            bar=[p+n*(LIFT+WELT*.6)+d*(-PITCH*.32),p+n*(LIFT+WELT*1.05),p+n*(LIFT+WELT*.6)+d*(PITCH*.32)]
            tube(bar,[n,n,n],STITCH,[w,w,w],[c,c,c],4)
            stitches+=1
    bm.free()
    report['garments'][key]={'border_loops':len(loops),'welt_cm':round(welt_cm,1),'stitches':stitches}
    print('SEAMS',key,report['garments'][key],flush=True)
mesh=bpy.data.meshes.new('SK_Rigger_Seams')
mesh.from_pydata(xyz,[],faces);mesh.update()
mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
thread=bpy.data.materials.get('Thread') or bpy.data.materials.new('Thread')
assert thread.name=='Thread'
thread.use_nodes=True;thread.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.71
mesh.materials.append(thread)
col=mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT')
col.data.foreach_set('color',np.asarray(rgb,'f').ravel());mesh.color_attributes.active_color=col
mesh.uv_layers.new(name='Atlas')
obj=bpy.data.objects.new('SK_Rigger_Seams',mesh);S.collection.objects.link(obj)
obj.parent=rig;obj.modifiers.new('Skin','ARMATURE').object=rig
groups={}
for j,w in enumerate(weights):
    total=sum(w.values()) or 1.
    for k,val in w.items():groups.setdefault(k,[]).append((j,val/total))
for k,items in groups.items():
    g=obj.vertex_groups.new(name=k)
    for j,val in items:g.add([j],val,'REPLACE')
bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);obj.select_set(True);bpy.context.view_layer.objects.active=rig
p=D/'SK_Rigger_Seams.fbx'
bpy.ops.export_scene.fbx(filepath=str(p),check_existing=False,use_selection=True,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,mesh_smooth_type='FACE',
    use_triangles=True,use_tspace=False,prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
tri=sum(len(f)-2 for f in faces)
report.update(asset='SK_Rigger_Seams',sha=hashlib.sha256(p.read_bytes()).hexdigest(),vertices=len(xyz),slots=['Thread'],triangles=tri,bones=body['bones'])
A.pose_position='POSE'
for o in S.objects:
    if o.type=='MESH' and o.name.removeprefix('SK_Rigger_') in ('Base','Face'):o.hide_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Rigger.blend'),compress=True)
(D/'Seams.json').write_text(json.dumps(report,indent=2))
print('SEAMS_OK',len(xyz),tri,flush=True)
