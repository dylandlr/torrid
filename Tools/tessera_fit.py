"""Tailor the original cuff and bind a 216 degree mechanical pace gauge in centimetres.

The hand is read from Art/Rill/Nacre, or from Art/Rill/Thenar when TORRID_PALM=Thenar is set. For Thenar the sleeve follows
the forearm only. For Nacre, whose skin bends inside the cuff, the cuff, lining and dial still bend with the hand.
Nacre writes to Art/Tessera. Thenar writes SK_TesseraThenar.fbx, Tailor.blend and Gauge.json to Art/Tessera/Thenar.
"""
from pathlib import Path
from math import sin,cos,pi,tau,radians,atan2
import bpy,bmesh,numpy as np,hashlib,json,os
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
out=R/'Art/Tessera'
palm=os.environ.get('TORRID_PALM','Nacre')
assert palm in ('Nacre','Thenar')
if palm=='Thenar':out=out/'Thenar'
bpy.ops.wm.open_mainfile(filepath=str(R/'Art/Rill'/palm/'Hands.blend'),load_ui=False,use_scripts=False)
S=bpy.context.scene
rig=bpy.data.objects['Armature']
rig.data.pose_position='REST'
S.frame_set(1)
old=bpy.data.objects['SK_Rigger_Cuffs']
w=rig.data.bones['hand.L'].head_local.copy()
origin=w+Vector((0,-6.1,0))
m=old.data.copy()
# Identify the obsolete stud by connected parts, retaining the two side rivets.
bm=bmesh.new();bm.from_mesh(m)
seen=set();rem=[]
for v in bm.verts:
    if v in seen:continue
    group={v};stack=[v]
    while stack:
        a=stack.pop()
        for edge in a.link_edges:
            b=edge.other_vert(a)
            if b not in group:group.add(b);stack.append(b)
    seen.update(group)
    pt=sum((a.co for a in group),Vector())/len(group)-origin
    if abs(pt.x)<2 and abs(pt.y)<1 and pt.z>2.9:rem.extend(group)
assert len(rem)==236*3+148*3+164,len(rem)
bmesh.ops.delete(bm,geom=rem,context='VERTS')
bm.to_mesh(m);bm.free();m.update()
xyz=[v.co[:] for v in m.vertices]
groups=[{old.vertex_groups[g.group].name:g.weight for g in v.groups} for v in m.vertices]
names={key for g in groups for key in g}
# The Thenar sleeve ends short of the wrist, so it rolls with the forearm and never bends with the hand. The hand groups stay, empty.
for g in groups if palm=='Thenar' else ():
    for side in 'LR':
        if 'hand.'+side in g:g['twist_02.'+side]=g.get('twist_02.'+side,0)+g.pop('hand.'+side)
colors=[c.color[:] for c in m.color_attributes['Base'].data]
faces=[];mats=[];uv=[];smooth=[]
rims={'L':set(),'R':set()};caps=0
for p in m.polygons:
    ix=list(p.vertices)
    side='L' if p.center.x<0 else 'R'
    if p.material_index==0 and abs(p.center.y-28.42)<.0005 and all(np.hypot((abs(xyz[j][0])-18)/3.71,(xyz[j][2]+40)/3)<.9 for j in ix):
        rims[side].update(ix);caps+=1;continue
    faces.append(ix)
    mat=p.material_index;mats.append(mat)
    coords=[m.uv_layers[0].data[j].uv[:] for j in p.loop_indices]
    if mat in (1,2,3):
        # The old front projection stretched grain along the flanks.
        rel=[Vector(xyz[j])-rig.data.bones['hand.R' if xyz[j][0]>0 else 'hand.L'].head_local for j in ix]
        angles=[atan2(q.z,q.x)/tau for q in rel]
        wrap=max(angles)-min(angles)>.5
        coords=[((a+int(wrap and a<0))*2,q.y/12) for a,q in zip(angles,rel)]
        if mat==3:
            for j in ix:colors[j]=(.052,.149,.132,1)
    uv.extend(coords);smooth.append(p.use_smooth)
# The dial rides on the cuff. One mix of bones for every part keeps the pivot, cap and scale aligned. On Thenar the mix is the
# forearm alone, so the wrist can bend without moving the dial.
mount={'twist_02.L':1.} if palm=='Thenar' else {'twist_02.L':.71,'hand.L':.29}
brass=(.81,.59,.31,1);bronze=(.39,.21,.09,1);ruby=(.72,.033,.012,1)
def vertex(p,tint,bones=mount):
    xyz.append(tuple(p));colors.append(tint);groups.append(bones);return len(xyz)-1
def face(indices,slot=2,flat=False,planar=False):
    faces.append(indices);mats.append(slot);smooth.append(not flat)
    for j in indices:
        q=Vector(xyz[j])-origin
        uv.append((.5+q.x/3.36,.5+q.y/3.36) if planar else (.45+q.x*.16+q.z*.045,.5+q.y*.16+q.z*.092))
assert caps==76
# The previous mesh had a solid disc through each forearm. Keep its rim and
# turn it into a lined opening. Bind each new course like the underlying wrist.
for side,indices in rims.items():
    assert len(indices)==40
    home=rig.data.bones['hand.'+side].head_local
    ring=sorted(indices,key=lambda i:atan2(xyz[i][2]-home.z,xyz[i][0]-home.x))
    angles=[atan2((xyz[j][2]-home.z)/2.37,(xyz[j][0]-home.x)/3.13) for j in ring]
    for y,rx,rz in [(-3.58,3.39,2.68),(-4.2,3.47,2.79),(-5.8,3.59,2.94),(-7.45,3.7,3.11)]:
        hand=(9+y)/10
        g={'twist_02.'+side:1.} if palm=='Thenar' else {'twist_02.'+side:1-hand,'hand.'+side:hand}
        course=[]
        for k,i in enumerate(ring):
            phase=angles[k]
            pt=home+Vector((rx*cos(phase),y,rz*sin(phase)))
            if y==-3.58:
                xyz[i]=pt[:];continue
            course.append(vertex(pt,(.048,.058,.043,1),g))
        if not course:continue
        for k in range(40):
            j=(k+1)%40
            face([ring[k],course[k],course[j],ring[j]],1)
        ring=course
def lathe(x,y,profile,tint=brass,n=96):
    bands=[]
    for radius,z in profile:
        bands.append([vertex(origin+Vector((x+radius*cos(tau*k/n),y+radius*sin(tau*k/n),z)),tint) for k in range(n)])
    for a,b in zip(bands,bands[1:]+bands[:1]):
        for k in range(n):
            h=(k+1)%n
            face([a[k],a[h],b[h],b[k]])
def disk(x,y,r,z,slot,tint,n=80):
    center=vertex(origin+Vector((x,y,z)),tint)
    band=[vertex(origin+Vector((x+r*cos(tau*k/n),y+r*sin(tau*k/n),z)),tint) for k in range(n)]
    for j in range(n):face([center,band[j],band[(j+1)%n]],slot,True,slot==4)
lathe(0,0,[(1.51,3.12),(1.86,3.12),(2.02,3.3),(2.02,3.63),(1.96,3.74),(1.59,3.74)],bronze)
lathe(0,0,[(1.61,3.63),(1.97,3.63),(2.05,3.72),(2.05,3.78),(1.99,3.85),(1.9,3.86),(1.89,4.05),(1.83,4.105),(1.69,4.105),(1.625,4.04)])
lathe(0,0,[(1.9,3.89),(1.93,3.905),(1.93,3.96),(1.9,3.977)],bronze)
disk(0,0,1.68,3.967,4,(1,1,1,1),128)
for i in range(8):
    a=tau*(i+.5)/8
    x,y=1.765*cos(a),1.765*sin(a)
    lathe(x,y,[(.021,4.096),(.077,4.096),(.076,4.128),(.06,4.142),(.021,4.142)],bronze,20)
    disk(x,y,.026,4.14,2,bronze,16)
first=len(xyz)
# A solid lozenge, counterweight, hub and raised polished center ridge.
def needle(points,z,h,tint):
    rows=[[vertex(origin+Vector((x,y,zz)),tint) for x,y in points] for zz in (z,z+h)]
    a,b=rows
    for i in range(len(a)):
        j=(i+1)%len(a)
        face([a[i],a[j],b[j],b[i]],5,True)
    face(a[::-1],5,True);face(b,5,True)
needle([(-.12,-.49),(.12,-.49),(.107,.18),(.032,1.23),(0,1.31),(-.032,1.23),(-.107,.18)],4.007,.045,ruby)
needle([(-.032,.18),(.032,.18),(0,1.135)],4.052,.013,(.96,.43,.085,1))
last=len(xyz)
lathe(0,0,[(.07,3.96),(.152,3.96),(.152,4.08),(.114,4.143),(.07,4.143)],n=48)
disk(0,0,.074,4.14,2,bronze,36)
# Stitches follow actual cross-section samples, sharing their endpoint skin weights.
for hand in ['hand.L','hand.R']:
    home=rig.data.bones[hand].head_local.copy()
    for off in (-5.2,-7.0):
        ring=[i for i,v in enumerate(m.vertices) if abs(v.co.y-home.y-off)<.002 and abs(v.co.x-home.x)<6]
        ring.sort(key=lambda j:atan2(xyz[j][2]-home.z,xyz[j][0]-home.x))
        assert len(ring)==40,(off,len(ring))
        for j,u in enumerate(ring):
            a,b=Vector(xyz[u]),Vector(xyz[ring[(j+1)%40]])
            mid=(a+b)/2-home
            outward=Vector((mid.x,0,mid.z)).normalized()
            bands=[]
            for t,rad in ((.1,.012),(.19,.041),(.73,.041),(.82,.012)):
                pt=a.lerp(b,t)+outward*.03+Vector((0,(t-.46)*.075,0))
                bands.append([vertex(pt+(outward*cos(k*tau/6)+Vector((0,1,0))*sin(k*tau/6))*rad,(.69,.39,.14,1),groups[u]) for k in range(6)])
            for p,q in zip(bands,bands[1:]):
                for k in range(6):face([p[k],p[(k+1)%6],q[(k+1)%6],q[k]],3)
            face(bands[0][::-1],3,True);face(bands[-1],3,True)
mesh=bpy.data.meshes.new('SK_Tessera')
mesh.from_pydata(xyz,[],faces);mesh.update()
obj=bpy.data.objects.new(mesh.name,mesh)
S.collection.objects.link(obj)
obj.parent=rig;obj.modifiers.new('Native pose','ARMATURE').object=rig
for tag in ['Braid','Leather','Brass','Piping','Cistern','Pointer']:
    mesh.materials.append(bpy.data.materials.new('M_Tessera_'+tag))
mesh.polygons.foreach_set('material_index',np.array(mats,dtype=np.int32))
mesh.polygons.foreach_set('use_smooth',np.array(smooth,dtype=bool))
mesh.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(uv,dtype=np.float32).ravel())
mesh.color_attributes.new(name='Base',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',np.array(colors,dtype=np.float32).ravel())
for name in sorted(names|{key for g in groups for key in g}):
    vg=obj.vertex_groups.new(name=name)
    for i,b in enumerate(groups):
        if name in b:vg.add([i],b[name],'REPLACE')
obj.shape_key_add(name='Basis')
for j in range(13):
    if j==6:continue
    key=obj.shape_key_add(name='Pace%02d'%j,from_mix=False)
    key.value=0.
    angle=radians(18*(j-6))
    for i in range(first,last):
        x,y,z=Vector(xyz[i])-origin
        key.data[i].co=origin+Vector((x*cos(angle)+y*sin(angle),y*cos(angle)-x*sin(angle),z))
mesh.update()
old.hide_render=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=rig
rig.select_set(True);obj.select_set(True)
out.mkdir(parents=True,exist_ok=True)
f=out/(('SK_TesseraThenar' if palm=='Thenar' else mesh.name)+'.fbx')
bpy.ops.export_scene.fbx(filepath=str(f),check_existing=False,use_selection=True,global_scale=1.,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
    object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,
    use_armature_deform_only=True,armature_nodetype='NULL',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,prioritize_active_color=True,use_tspace=True,
    colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
rig.data.pose_position='POSE'
rig.animation_data.action=bpy.data.actions['A_Rigger_examine'];S.frame_set(44)

mesh.calc_loop_triangles()
report=dict(vertices=len(xyz),triangles=len(mesh.loop_triangles),pointer=[first,last],origin=origin[:],fbx=hashlib.sha256(f.read_bytes()).hexdigest())
(out/'Gauge.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Tailor.blend'),compress=True)
print('TESSERA GEO',report)
