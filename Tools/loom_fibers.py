"""Braid thread and short nap directly onto the final Livery bind mesh in cm.
Run with Blender 5.3 -b --factory-startup -P Tools/loom_fibers.py -- [--render] [Brine Marl]
"""
import bpy, json, sys, hashlib, random
import numpy as np
from pathlib import Path
from math import sin,cos,tau,pi,sqrt
from mathutils import Vector as V
from collections import Counter
R=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

class Filaments:
    def __init__(self,ob,edition):
        self.ob=ob
        self.points=[];self.faces=[];self.col=[];self.uv=[]
        self.weights=[]
        self.anchors=[];self.count=Counter()
        self.brine=edition=='Brine'
        self.rng=random.Random(281102 if self.brine else 303662)
        self.bind=np.zeros((len(ob.data.vertices),len(ob.vertex_groups)),float)
        for v in ob.data.vertices:
            for w in v.groups:self.bind[v.index,w.group]=w.weight
        self.xy=np.array([v.co[:] for v in ob.data.vertices])
        self.shade=np.array([v.color[:3] for v in ob.data.color_attributes['Base'].data])

    def tube(self,kind,points,widths,wt,dye,sides=3):
        # Parallel-transport a radial frame to avoid twisting triangular silk cross-sections.
        start=len(self.points)
        self.count[kind]+=1
        n=len(points)
        for i,p in enumerate(points):
            d=(points[min(n-1,i+1)]-points[max(0,i-1)]).normalized()
            x=(d.orthogonal() if i==0 else x-d*x.dot(d)).normalized()
            y=d.cross(x)
            for j in range(sides):
                a=tau*j/sides
                self.points.append(tuple(p+widths[i]*(cos(a)*x+sin(a)*y)))
                self.col.append((*dye[i],1))
                self.weights.append(wt[i])
                if i:
                    k=start+i*sides+j
                    l=start+i*sides+(j+1)%sides
                    self.faces.extend(((k-sides,l-sides,l),(l,k,k-sides)))
                    u=(i-1)/n;v=j/sides;uu=i/n;vv=(j+1)/sides
                    self.uv.extend(((u,v),(u,vv),(uu,vv),(uu,vv),(uu,v),(u,v)))
        # Flat cut ends terminate the thread even in macro back-lit views.
        for a,d in ((start,-1),(start+(n-1)*sides,1)):
            for j in range(1,sides-1):
                self.faces.append((a,a+j,a+j+1)[::d])
                self.uv.extend(((.5,.5),(1,0),(1,1)))
        return start

    def braid(self):
        # The two long leather perimeter cords each have 181 radial rings.
        m=self.ob.data
        ids=np.array([p.vertices[:] for p in m.polygons if p.material_index==1])
        used=set(ids.reshape(-1))
        edges={}
        for row in ids:
            for i in row:edges.setdefault(i,set()).update(row)
        bands=[]
        while used:
            q=[used.pop()];block=set(q)
            while q:
                j=q.pop()
                for i in edges[j]-block:
                    q.append(i);block.add(i);used.discard(i)
            if len(block)==181*8:bands.append(np.array(sorted(block)).reshape(181,8))
        assert len(bands)==2
        colors=[(.37,.165,.059),(.76,.468,.206),(.21,.079,.022)] if self.brine else [(.025,.093,.104),(.435,.349,.171),(.086,.275,.3)]
        for band in bands:
            xyz=self.xy[band]
            center=xyz.mean(1)
            upper=center[:,2].mean()>152
            assert np.max(np.abs(np.linalg.norm(xyz-center[:,None],axis=2)-.224))<.0001
            # Two or three spun plies ride the rounded binding, tucking into the overlap.
            spans=np.r_[0,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
            turns=round(spans[-1]/(.95 if upper else 1.09))
            ns=turns*10
            for ply in range(3 if upper else 2):
                path=[];widths=[];dyes=[];bind=[]
                for step,s in enumerate(np.linspace(.07,spans[-1]-.07,ns+1)):
                    j=np.searchsorted(spans,s)-1
                    t=(s-spans[j])/(spans[j+1]-spans[j])
                    p=V((1-t)*center[j]+t*center[j+1])
                    d=V(center[j+1]-center[j]).normalized()
                    r=V((p.x,p.y+.43,0)).normalized()
                    r=(r-d*d.dot(r)).normalized()
                    v=r.cross(d)
                    off=2*pi*ply/(3 if upper else 2)
                    a=tau*(turns*step/ns+.053*sin(.95*s))+off
                    h=min(step,ns-step)
                    delta=.053 if upper else .042
                    path.append(p+r*(.243+delta*cos(a)-.126*max(0,1-h/3))+v*(delta*sin(a)+(.029 if upper else -.011)))
                    widths.append((.049 if upper else .041)*(.98+.027*sin(2.4*s)))
                    dyes.append(np.array(colors[ply])*(.882+.067*sin(1.134*s+off)+.044*cos(1.9*a)))
                    bind.append((1-t)*self.bind[band[j]].mean(0)+t*self.bind[band[j+1]].mean(0))
                self.tube('upper_plies' if upper else 'lower_plies',path,widths,bind,dyes,4)
            # Whipping at intervals cinches the plies around the leather cord.
            for i in range(5,178,12 if self.brine else 15):
                p=V(center[i]);d=V(center[i+1]-center[i-1]).normalized()
                r=V((p.x,p.y+.43,0)).normalized();v=r.cross(d).normalized();r=d.cross(v).normalized()
                wt=self.bind[band[i]].mean(0)
                for age in (-1,1):
                    pts=[p+d*(.045*age+.007*a)+r*(.345*cos(a))+v*(.227*sin(a)) for a in np.linspace(-1.78,1.78,11)]
                    self.tube('binding_stitches',pts,[.033]*len(pts),[wt]*len(pts),[colors[0] if age<0 else colors[1]]*len(pts),4)
    def nap(self):
        # Select the visible panel sides. The outward-facing normal of a right-side
        # panel is mirrored by the left-side panel. Vertex color excludes the darker lining.
        m=self.ob.data
        tri=np.array([p.vertices[:] for p in m.polygons if p.material_index==0])
        aa,bb,cc=self.xy[tri].transpose(1,0,2)
        N=np.cross(bb-aa,cc-aa)
        area=np.linalg.norm(N,axis=1)/2.
        N/=2.*area[:,None]
        target=np.stack((aa[:,0],aa[:,1]+.43,np.maximum(0,151.5-aa[:,2])*2+2),axis=1)
        flip=(N*target).sum(1)<0
        N[flip]*=-1
        chroma=self.shade[tri].mean(axis=1)
        # The darkest outer panel is ochre lining (.65 red). Inner sides use .39 gain.
        ok=chroma.max(axis=1)>(.42 if self.brine else .331)
        area[~ok]=0.
        weights=(area*np.where(aa[:,2]>151.5,1.75,1.)*np.where(aa[:,1]<0,1.5,1.))
        assert np.count_nonzero(ok)>7000
        # Preserve actual source triangle weights, keeping roots fixed during shoulder rotation.
        gen=np.random.default_rng(37183 if self.brine else 17336)
        rand=self.rng.random
        for j in gen.choice(len(weights),size=3370,p=weights/weights.sum()):
            uv=self.rng.random(),self.rng.random()
            u,v=uv if sum(uv)<1 else (1-uv[0],1-uv[1])
            b=np.array([1-u-v,u,v])
            p=V(b@self.xy[tri[j]]);z=V(N[j])
            wt=b@self.bind[tri[j]]
            yarn=V(bb[j]-aa[j]).normalized()
            a=rand()*.91-.45+pi*self.rng.randrange(2)
            yarn=yarn*cos(a)+z.cross(yarn)*sin(a)
            # Some thread ends are raised and longer where weathering unravels the nap.
            worn=rand()<.081
            run=(.134+.18*rand()) if worn else (.074+.105*rand())
            arch=(.07+.078*rand()) if worn else (.033+.042*rand())
            r=(.009+.006*rand()) if worn else (.006+.004*rand())
            q=z.cross(yarn)*(rand()-.5)*.071
            pts=[p-z*.007,p+z*arch*.86+yarn*run*.47+q,p+z*arch*(1.2 if worn else .49)+yarn*run]
            dye=chroma[j]*(.39+.47*rand())+.027
            idx=self.tube('frayed_ends' if worn else 'nap',pts,[r,.81*r,.003],[wt]*3,[dye*.57,dye,dye*1.11])
            self.anchors.append((idx,tri[j],b))

    def mesh(self):
        name='SK_Fiber'
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces);mesh.update()
        assert not mesh.validate()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.faces),bool))
        mesh.uv_layers.new(name='Atlas').data.foreach_set('uv',np.array(self.uv,'f').ravel())
        mesh.color_attributes.new(name='Base',domain='POINT',type='FLOAT_COLOR').data.foreach_set('color',np.array(self.col,'f').ravel())
        mesh.color_attributes.active_color=mesh.color_attributes['Base']
        mesh.materials.append(self.ob.data.materials['Thread'])
        mesh.calc_tangents()
        obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
        obj.parent=self.ob.parent
        obj.modifiers.new('Skin','ARMATURE').object=obj.parent
        weights=np.array(self.weights)
        assert np.allclose(weights.sum(1),1.)
        for k,g in enumerate(self.ob.vertex_groups):
            group=obj.vertex_groups.new(name=g.name)
            near=weights[:,k]>.999999
            ids=np.where(near)[0].tolist()
            if ids:group.add(ids,1.,'REPLACE')
            for j in np.where((weights[:,k]>1e-6)&~near)[0]:
                group.add([int(j)],float(weights[j,k]),'REPLACE')
        return obj

    def check(self,obj):
        scene=bpy.context.scene;rig=obj.parent
        def pose(o):
            now=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            xyz=np.empty((len(o.data.vertices),3),'f')
            now.data.vertices.foreach_get('co',xyz.ravel())
            assert np.isfinite(xyz).all()
            return xyz
        roots,ids,w=map(np.array,zip(*self.anchors))
        drift={}
        rig.data.pose_position='POSE'
        for a in bpy.data.actions:
            if not a.name.startswith('A_Rigger_') or '.' in a.name:continue
            rig.animation_data.action=a
            worst=0.
            for frame in np.linspace(*a.frame_range,6):
                scene.frame_set(round(frame))
                skin=pose(self.ob);mesh=pose(obj)
                center=mesh[roots[:,None]+np.arange(3)[None,:]].mean(1)
                goal=(skin[ids]*w[:,:,None]).sum(1)
                worst=max(worst,float(np.linalg.norm(goal-center,axis=1).max()))
            drift[a.name]=worst
        rig.data.pose_position='REST'
        assert len(drift)>=5 and max(drift.values())<.035,drift
        return drift

def produce(ed,render):
    src=R/'Previews/Iris'/ed/'Livery.blend'
    out=R/'Art/Player/Loom'/ed
    out.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    scene=bpy.context.scene
    ref=scene.objects['SK_Rigger_Livery'];rig=ref.parent
    assert rig.name=='Armature' and len(rig.data.bones)==64 and abs(scene.unit_settings.scale_length-.01)<1e-6
    rig.data.pose_position='REST'
    rig.hide_set(False);ref.hide_set(False)
    f=Filaments(ref,ed)
    f.braid();f.nap();obj=f.mesh()
    drift=f.check(obj)
    scene.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj,rig):o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    dst=out/'SK_Fiber.fbx'
    bpy.ops.export_scene.fbx(filepath=str(dst),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)
    meta=dict(vertices=len(obj.data.vertices),triangles=len(obj.data.polygons),slots=['Thread'],bones=len(rig.data.bones),
              strands=f.count,max_root_distance_cm=drift,sha256=sha(dst),livery_sha256=sha(R/'Art/Player'/ed/'SK_Rigger_Livery.fbx'))
    (out/'Fiber.json').write_text(json.dumps(meta,indent=2))
    print('FIBER PASS',ed,meta,flush=True)
    if render:
        camera=scene.camera
        for ob in scene.objects:
            if ob.type=='MESH':ob.hide_render=ob not in (obj,ref)
        camera.data.type='ORTHO'
        camera.data.ortho_scale=14.
        location=V((0,-13.7,152.45))
        camera.location=V((7,-69,166))
        camera.rotation_euler=(location-camera.location).to_track_quat('-Z','Y').to_euler()
        scene.render.resolution_x=1100;scene.render.resolution_y=690;scene.render.resolution_percentage=100
        scene.cycles.samples=8
        scene.render.filepath=str(out/'Fiber.png')
        bpy.ops.render.render(write_still=True)

def roundtrip(ed):
    out=R/'Art/Player/Loom'/ed
    src=R/'Art/Player'/ed/'SK_Rigger_Livery.fbx'
    meta=json.loads((out/'Fiber.json').read_text())
    assert sha(src)==meta['livery_sha256']
    assert sha(out/'SK_Fiber.fbx')==meta['sha256']
    binds={}
    for name,path in [('livery',src),('fiber',out/'SK_Fiber.fbx')]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False,colors_type='SRGB')
        rig,=[x for x in bpy.context.scene.objects if x.type=='ARMATURE']
        mesh,=[x for x in bpy.context.scene.objects if x.type=='MESH']
        assert len(rig.data.bones)==64 and mesh.parent==rig
        bind={b.name:np.asarray(rig.matrix_world@b.matrix_local) for b in rig.data.bones}
        binds[name]=bind
        if name=='fiber':
            assert [x.name for x in mesh.data.materials]==['Thread']
            assert len(mesh.data.polygons)==meta['triangles']
            assert len(mesh.data.uv_layers)==1
            assert len(mesh.data.color_attributes)==1
            assert all(abs(sum(w.weight for w in v.groups)-1)<.0001 for v in mesh.data.vertices)
            assert min(p.area for p in mesh.data.polygons)>0
    assert set(binds['fiber'])==set(binds['livery'])
    err=max(np.abs(binds['fiber'][k]-binds['livery'][k]).max() for k in binds['fiber'])
    assert err<.0001
    print('FIBER ROUNDTRIP PASS',ed,'max bind difference',err,flush=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for ed in [s for s in args if s in ('Brine','Marl')] or ['Brine','Marl']:
        if '--check' in args:roundtrip(ed)
        else:produce(ed,'--render' in args)

