"""Locomotion clothing pass. Keep loose hems centred and shoulder bags out of wrist weights."""
import bpy,numpy as np
def coat(rig,actor,path,binding,profile):
    if profile not in ('smock','skirt'):raise ValueError(profile)
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.find_armature()==rig)
    info=np.load(binding)
    first=int(info['first']);original=int(info['original'])
    names=['root','pelvis','spine','thigh_L','thigh_R','shin_L','shin_R','foot_L','foot_R']
    groups={k:obj.vertex_groups.get(k) or obj.vertex_groups.new(name=k) for k in names}
    def ramp(v):
        a=max(0,min(1,v))
        return a*a*(3-2*a)
    # Trace the actual islands of both boots. Never drag a skirt vertex along with the heel.
    feet=set()
    if profile=='skirt':
        vs=info['a'][:first,:3].round(3)
        low=np.flatnonzero(vs[:,2]<23)
        points={tuple(vs[i]):[] for i in low}
        for i in low:points[tuple(vs[i])].append(int(i))
        graph={int(i):set(points[tuple(vs[i])]) for i in low}
        for tri in info['tr']:
            if max(tri)<first and all(i in graph for i in tri):
                for i in tri:graph[i].update(tri)
        todo=list(np.flatnonzero(vs[:,2]<6))
        while todo:
            i=todo.pop()
            if i in feet:continue
            feet.add(i);todo.extend(graph[i]-feet)
    count=0
    sleeve=np.zeros(len(obj.data.vertices),bool)
    for v in obj.data.vertices:
        x,y,z=v.co
        if v.index>=first or z>121:continue
        a=abs(x);side='_L' if x<0 else '_R'
        if profile=='smock':
            if z<56:continue
            sleeve[v.index]=z>=92 and a>20.4 and -10<y<14
            if sleeve[v.index] or (z>107 and a>18 and -10<y<13):continue
            t=ramp((z-91)/24)
            leg=ramp((83-z)/28)
            w={'pelvis':1-t-leg,'spine':t,'thigh'+side:leg}
        else:
            sleeve[v.index]=z>=84 and ((x>18.6 and -13<y<6) or (x<-17 and -15.7<y<-4))
            if sleeve[v.index] or (z>105 and a>17 and y<6):continue
            if v.index in feet:
                w={'foot'+side:1}
            else:
                p=ramp((x+23.)/46.)
                t=ramp((96-z)/68.)
                w={'root':.60*t,'pelvis':1-.92*t,'thigh_L':.32*t*(1-p),'thigh_R':.32*t*p}
        for idx in [g.group for g in v.groups]:obj.vertex_groups[idx].remove([v.index])
        best=sorted(((k,u) for k,u in w.items() if u>.001),key=lambda p:-p[1])[:4]
        total=sum(u for k,u in best)
        for k,u in best:groups[k].add([v.index],u/total,'REPLACE')
        count+=1
    # An inner undercoat follows the pelvis. Project original garment texels from the side
    # panels onto this continuous liner, behind the separate sleeves.
    import math
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    # Release fused triangles below the armpits along the inside of the sleeve.
    import bmesh
    bm=bmesh.new();bm.from_mesh(obj.data)
    seam=[f for f in bm.faces if max(v.co.z for v in f.verts)<111 and all(v.index<first for v in f.verts) and len({sleeve[v.index] for v in f.verts})>1]
    if seam:
        print('Released',len(seam),'fused sleeve faces',flush=True)
        bmesh.ops.delete(bm,geom=seam,context='FACES_ONLY')
        uv=bm.loops.layers.uv.active;deform=bm.verts.layers.deform.verify()
        bm.verts.ensure_lookup_table()
        pool=[]
        for v in bm.verts:
            x,y,z=v.co
            if 52<z<116 and not sleeve[v.index] and abs(x)<20 and y<-5 and v.index<first and v.link_loops:
                pool.append((v.co.copy(),next(iter(v.link_loops))[uv].uv.copy()))
        tree=KDTree(len(pool))
        for i,(co,tex) in enumerate(pool):tree.insert(co,i)
        tree.balance()
        rows=[(66,14,12),(73,18,13),(82,20,14),(91,20.5,14.5),(101,19,14),(113,16,11),(117,12,8)] if profile=='skirt' else [(78,12,8),(86,16,12),(94,18,11),(104,17,11),(113,14,8)]
        for side in (-1,1):
            grid=[]
            for z,r,h in rows:
                line=[]
                for j in range(19):
                    a=(j/18-.5)*math.pi
                    v=bm.verts.new((side*r*math.cos(a),h*math.sin(a),z))
                    w=ramp((z-90)/20)
                    v[deform][groups['pelvis'].index]=1-w
                    v[deform][groups['spine'].index]=w
                    line.append(v)
                grid.append(line)
            for below,above in zip(grid,grid[1:]):
                for j in range(18):
                    ring=[below[j],below[j+1],above[j+1],above[j]]
                    f=bm.faces.new(ring if side>0 else ring[::-1])
                    f.smooth=True;f.material_index=0
                    p=f.calc_center_median()
                    _,i,_=tree.find((p.x*.76,-13,p.z))
                    for loop in f.loops:
                        rel=loop.vert.co-p
                        loop[uv].uv=pool[i][1]+Vector((rel.y*.001,rel.z*.001))
        bm.to_mesh(obj.data);obj.data.update()
    bm.free()
    print('GARMENT',actor,count,flush=True)
    obj.select_set(True);rig.data.pose_position='REST'
    result=bpy.ops.export_scene.fbx(filepath=str(path/('SK_EX_'+actor+'.fbx')),check_existing=False,use_selection=True,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',object_types={'ARMATURE','MESH'},
        primary_bone_axis='Y',secondary_bone_axis='X',add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,embed_textures=False,path_mode='STRIP',bake_anim=False)
    assert 'FINISHED' in result
    obj.select_set(False);rig.data.pose_position='POSE'
