"""Dress the LoomCoat bind mesh with a separate, weighted Thread layer.
Blender 5.3 -b --factory-startup -P Tools/patina_thread.py -- [--render] [Brine Marl]
Geometry is in cm. The original panels, brass, piping and SK_Fiber are left intact.
"""
from pathlib import Path
from math import pi,sin,cos,tau
import bpy,sys,json
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'Tools'))
import player_layers as layers
from loom_fibers import Filaments,sha

NAME='SK_Rigger_PatinaThread'
SCRATCH=R/'Saved/Patina/Thread'

class Pattern(layers.Cut):
    """Recover the numbered panel ranges and dashed seams from the original cut.
    Geometry is taken from the exported FBX after verifying this layout.
    """
    def __init__(self):
        super().__init__()
        self.panels=[]
        self.rows=[]
    def make(self,rig):return self
    def panel(self,fn,slot,c,n,m,*args,**kw):
        start=len(self.xyz)
        self.panels.append((start,start+(n+1)*(m+1),slot,fn.__name__))
        super().panel(fn,slot,c,n,m,*args,**kw)
    def seam(self,fn,r,slot,c,n,height=0,dash=False):
        if dash:
            start=len(self.xyz)
            # Every original stitch consists of four four-sided rings.
            ids=np.arange(start,start+16*n).reshape(n,4,4)
            self.rows.append((self.panels[-1],r,ids,[fn((i+.5)/n)[1] for i in range(n)]))
        super().seam(fn,r,slot,c,n,height,dash)

def source(ed):
    src=R/'Art/Player/Loom'/ed/'SK_Rigger_LoomCoat.fbx'
    meta=json.loads(src.with_name('LoomCoat.json').read_text())
    assert sha(src)==meta['sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length=.01
    bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,colors_type='SRGB')
    ob,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    m=ob.data
    assert len(ob.parent.data.bones)==64 and len(m.vertices)==meta['vertices']
    assert [slot.name for slot in m.materials]==meta['slots']
    xyz=np.array([v.co[:] for v in m.vertices])
    tri=np.array([p.vertices[:] for p in m.polygons])
    bind=np.zeros((len(xyz),len(ob.vertex_groups)))
    for v in m.vertices:
        for w in v.groups:bind[v.index,w.group]=w.weight
    colors=np.empty((len(m.loops),4),'f')
    assert m.color_attributes['Base'].domain=='CORNER'
    m.color_attributes['Base'].data.foreach_get('color',colors.ravel())
    uv=np.empty((len(m.loops),2),'f')
    m.uv_layers.active.data.foreach_get('uv',uv.ravel())
    shade=np.empty_like(xyz)
    shade[tri.ravel()]=colors[:,:3]
    tested=layers.Cut
    try:
        layers.Cut=Pattern
        pattern=layers.tailor(ed,None)
    finally:layers.Cut=tested
    assert np.max(abs(xyz-np.array(pattern.xyz)))<.00001
    assert np.max(abs(shade-np.array(pattern.colors)[:,:3]))<.005
    # Original action library is the canonical export skeleton. Check both
    # coordinates and skin weights before using it to animate the sampled FBX.
    names=list(ob.vertex_groups.keys())
    bpy.ops.wm.open_mainfile(filepath=str(R/'Previews/Iris'/ed/'Livery.blend'),load_ui=False)
    ref=bpy.data.objects['SK_Rigger_Livery']
    ref.parent.data.pose_position='REST'
    obj=Embroidery(ref,ed)
    assert names==list(ref.vertex_groups.keys())
    assert np.max(abs(obj.xy-xyz))<1e-5 and np.max(abs(obj.bind-bind))<1e-5
    obj.xy,obj.bind,obj.shade=xyz,bind,shade
    obj.coat_sha=meta['sha256']
    obj.panels={};obj.charts={}
    for panel in pattern.panels:
        a,b,slot,key=panel
        mask=(tri.min(1)>=a)&(tri.max(1)<b)
        faces=tri[mask]
        obj.charts[panel]=uv.reshape(-1,3,2)[mask]
        obj.panels[panel]=(faces,BVHTree.FromPolygons(xyz,faces,all_triangles=True))
    obj.pattern=pattern
    obj.anchor=[]
    return obj

class Embroidery(Filaments):
    def vertex(self,p,wt,dye):
        i=len(self.points)
        self.points.append(tuple(p))
        self.weights.append(wt)
        self.col.append((*np.clip(dye,0,1),1))
        return i

    def strip(self,kind,rows):
        last=None
        self.count[kind]+=1
        for j,(p,half,wt,dye) in enumerate(rows):
            i=self.vertex(p-half,wt,dye)
            self.vertex(p+half,wt,dye)
            if last is not None:
                a=(j-1)/(len(rows)-1);b=j/(len(rows)-1)
                self.faces.extend([(last,i+1,last+1),(last,i,i+1)])
                self.uv.extend([(0,a),(1,b),(1,a),(0,a),(0,b),(1,b)])
            last=i
        return i-2*(len(rows)-1)

    def pin(self,panel,point,out):
        faces,tree=self.panels[panel]
        p,n,k,d=tree.find_nearest(point)
        if n.dot(out)<0:n=-n
        tri=faces[k]
        a,b,c=map(V,self.xy[tri])
        coeff=np.array(barycentric_transform(p,a,b,c,V((1,0,0)),V((0,1,0)),V((0,0,1))))
        coeff=np.clip(coeff,0.,1.);coeff/=coeff.sum()
        return p,n,coeff@self.bind[tri],coeff@self.shade[tri],tri,coeff

    def puncture(self,panel,point,d,out,quality):
        # Dark center, raised compression ring and slightly paler worn lip.
        # This is a shallow relief; the original garment remains watertight.
        p,n,wt,col,tri,coeff=self.pin(panel,point,out)
        leather=panel[2]==1
        x=(d-n*d.dot(n)).normalized();y=n.cross(x)
        center=self.vertex(p+n*.007,wt,col*.039)
        self.anchor.append((center,center,tri,coeff))
        sides=8 if quality else 5
        prev=None
        r=self.rng.uniform
        width=(.102 if leather else .094)*r(.88,1.12)
        surface=col*(.47 if leather else .36)
        rings=[(.46,.010,col*.073),(.82,.028,surface*1.67+.015),(1.21,-.005,surface*.74)]
        if not quality:rings=[(.68,.016,col*.074),(1.07,-.004,surface*1.08)]
        for scale,height,c in rings:
            ring=[]
            for k in range(sides):
                angle=k*tau/sides
                delta=x*cos(angle)+y*(sin(angle)*.88)
                ring.append(self.vertex(p+delta*(width*scale*r(.95,1.05))+n*height,wt,c))
            for k in range(sides):
                j=(k+1)%sides
                if prev:
                    self.faces.extend([(prev[k],ring[k],ring[j]),(prev[k],ring[j],prev[j])])
                    self.uv.extend([(.2,0),(.8,0),(.8,1),(.2,0),(.8,1),(.2,1)])
                else:
                    self.faces.append((center,ring[k],ring[j]))
                    self.uv.extend([(.5,0),(1,1),(0,1)])
            prev=ring
        self.count['leather_punctures' if leather else 'twill_punctures']+=1
        return p,n,wt

    def stitch(self,panel,rad,ids,entry,exit,n,quality):
        r=self.rng.uniform
        leather=panel[2]==1
        m=self.xy[ids].mean(1)
        d=V(m[-1]-m[0]).normalized()
        across=n.cross(d).normalized()
        p,u,wa=entry;q,v,wb=exit
        drift=r(-.022,.022)
        # Pull a saddle stitch down into each shared puncture. Vary tension
        # and slant, keeping each new core in contact with the old thread.
        path=[p-u*.019,p.lerp(V(m[0]),.65)+n*.043,V(m[1])+across*drift+n*.011,
              V(m[2])+across*drift+n*r(.007,.024),q.lerp(V(m[3]),.65)+n*.043,q-v*.019]
        weights=[wa,*self.bind[ids].mean(1),wb]
        dye=np.array([.67,.438,.197] if self.brine else [.582,.407,.204])*r(.82,1.09)
        widths=[rad*t for t in (.44,.98,1.07,1.05,.99,.44)]
        if not quality:
            path=[path[k] for k in (0,2,3,5)]
            weights=[weights[k] for k in (0,2,3,5)]
            widths=[widths[k] for k in (0,2,3,5)]
        dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(path),axis=0),axis=1))]
        self.tube('saddle',path,widths,weights,[dye*(.24+.59*max(0.,sin(pi*t/dist[-1]))**.6) for t in dist])
        if not quality:return
        # A curved bed of leather or shadowed yarn under the stitch.
        bed=[]
        for j,at in enumerate(path):
            a,b,w,color,_,_=self.pin(panel,at,n)
            bed.append((a+b*.009,across*r(.071,.093),w,color*(.19 if leather else .22)))
        self.strip('stitch_bed',bed)
        # Spun ply rotates around the thread as it enters and leaves the hole.
        phase=r(0,tau)
        turns=r(2.17,2.86)
        helix=[];bind=[];radius=[];color=[]
        for s in np.linspace(.02,.98,16):
            t=s*dist[-1]
            k=max(0,np.searchsorted(dist,t)-1)
            f=(t-dist[k])/(dist[k+1]-dist[k])
            a=phase+s*tau*turns
            rw=(1-f)*widths[k]+f*widths[k+1]
            axis=(path[k+1]-path[k]).normalized()
            oriented=axis.cross(across).normalized()
            helix.append(path[k].lerp(path[k+1],f)+(across*cos(a)+oriented*sin(a))*rw*.96)
            bind.append(weights[k]*(1-f)+weights[k+1]*f)
            radius.append(rad*(.27+.15*sin(pi*s)))
            color.append(dye*(.30+.96*sin(pi*s)**.54)*(.84+.27*sin(a+1.12)))
        self.tube('spun_ply',helix,radius,bind,color)
        for i in range(self.rng.randrange(4)):
            k=self.rng.randint(3,11)
            a=helix[k]
            along=d*r(.06,.18)
            bend=across*r(-.124,.124)+n*r(.038,.125)
            line=[a,a+along*.41+bend*.73,a+along+bend,a+along*1.33+bend*.68]
            self.strip('loose_stitch_end',[(t,across*w,bind[k],dye*h)
                        for t,w,h in zip(line,[.009,.008,.005,.002],[.73,1.,1.21,1.1])])

    def seams(self):
        for panel,rad,ids,normals in self.pattern.rows:
            center=self.xy[ids].mean(2)
            previous=None
            for i,(rings,n) in enumerate(zip(ids,normals)):
                a,b,c,d=map(V,center[i])
                x,y,z=(a+d)*.5
                if z<141.5 or (y>6 and z<152) or (y>1. and z>=152):continue
                quality=(y<-5.7 and z>145 and abs(x)<16) or (panel[3]=='board' and y<0)
                start=a if i==0 else a.lerp(V(center[i-1,-1]),.5)
                end=d if i==len(ids)-1 else d.lerp(V(center[i+1,0]),.5)
                direction=(d-a).normalized()
                left=previous[1] if previous and previous[0]==i-1 else self.puncture(panel,start,direction,n,quality)
                right=self.puncture(panel,end,direction,n,quality)
                previous=(i,right)
                self.stitch(panel,rad,rings,left,right,n,quality)
        print('Seams',len(self.faces),self.count,flush=True)


    def distress(self):
        # Favor rubbing zones. Weight each candidate by its own panel area
        # so tiny placket triangles cannot monopolize the wear distribution.
        pool=[[],[]]
        for panel,(tri,tree) in self.panels.items():
            slot=panel[2];key=panel[3]
            xyz=self.xy[tri]
            a,b,c=xyz.transpose(1,0,2)
            normal=np.cross(b-a,c-a)
            area=np.linalg.norm(normal,axis=1)
            normal/=area[:,None]
            x,y,z=xyz.mean(1).T
            if key in ('board','loop'):
                outward=np.stack((x*.012,y*.06,np.ones_like(z)),axis=1)
            else:
                outward=np.stack((x,y+.43,2+np.maximum(0,151.4-z)),axis=1)
            normal[(normal*outward).sum(1)<0]*=-1
            w=area*np.where((y<-8)&(abs(x)<13.),5.2,.45)*np.where(z>145.,1.,.14)
            if key=='fold':w*=.97
            if key=='collar' and not self.brine:w*=.37
            if key in ('latch','tab'):w*=2.44
            if key=='board':w*=.84
            # Worn patches follow the weave instead of an even scatter.
            w*=1.21+.43*np.sin(.82*x+.44*y+1.67*z)+.33*np.cos(.97*x-2.39*z)
            for j in np.flatnonzero((y<2)&(z>142)&(w>0)):
                pool[slot].append((tri[j],normal[j],self.charts[panel][j],panel,w[j]))
        gen=np.random.default_rng(726702 if self.brine else 84092)
        r=self.rng.uniform
        for slot,choices in enumerate(pool):
            prob=np.array([item[-1] for item in choices])
            for i,j in enumerate(gen.choice(len(prob),size=(9300,372)[slot],p=prob/prob.sum())):
                tri,normal,chart,panel,_=choices[j]
                a,b=r(0,1),r(0,1)
                if a+b>1:a,b=1-a,1-b
                coeff=np.array([1-a-b,a,b])
                wt=coeff@self.bind[tri]
                p=V(coeff@self.xy[tri]);n=V(normal)
                cloth=coeff@self.shade[tri]
                du,dv=np.linalg.solve(chart[1:]-chart[0],self.xy[tri[1:]]-self.xy[tri[0]])
                if slot==1:
                    # Fine rubbed creases. One edge picks up dust while the
                    # other side carries a thinner dark indentation.
                    alpha=r(-1.37,1.37)+.54*sin(p.x*.91+p.z)
                    direction=V(du).normalized()
                    x=direction*cos(alpha)+n.cross(direction)*sin(alpha)
                    y=n.cross(x)
                    run=r(.073,.29) if i<341 else r(.28,.64)
                    span=r(.003,.011)
                    kink=r(-.14,.14)
                    scratch=[p+x*(t*run)+y*(kink*run*sin(4*t)+r(-.009,.009)) for t in (0,.24,.53,.77,1)]
                    # Prevent a crease extrapolating off the edge of a strap.
                    fitted=[self.pin(panel,at,n) for at in scratch]
                    if any((raw-f[0]).length>.024 for raw,f in zip(scratch,fitted)):continue
                    if any((a[0]-b[0]).length<.011 for a,b in zip(fitted,fitted[1:])):continue
                    for h in (-1,1):
                        pigment=cloth*.175 if h<0 else cloth*r(.71,1.19)+np.array([.021,.012,.006])
                        rows=[]
                        for k,(at,sn,sw,*_) in enumerate(fitted):
                            depth=.006 if h<0 else .009
                            rows.append((at+y*(span*h)+sn*depth,y*(span*(.35+.71*sin(k*pi/4))),sw,pigment))
                        self.strip('leather_crease' if h<0 else 'burnished_edge',rows)
                    continue
                # Resolve which yarn floats above the other in Loom's broken
                # twill. Warp changes direction every sixteen ends.
                u,v=coeff@chart
                end,pick=round(256*u),round(256*(1-v))
                shaft=end if end%32<16 else 1-end
                warp=(pick-shaft)%4<2
                axis=V(dv if warp else du).normalized()
                if r(0,1)<.5:axis=-axis
                fray=i<1560
                angle=r(-.8,.8) if fray else r(-.33,.33)
                x=axis*cos(angle)+n.cross(axis)*sin(angle)
                y=n.cross(x)
                dye=cloth*r(.235,.82)+.029
                if fray:
                    # Kinked pulled loops emerge at a crossing and curl back.
                    run=r(.098,.287);lift=r(.041,.123);slant=r(-.095,.095)
                    if i<152:run*=1.45;lift*=1.3;dye=dye*.8+.081
                    rows=[]
                    for t,width in zip((0.,.23,.54,.81,1.),(.011,.013,.011,.007,.003)):
                        pos=p+x*(t*run)+y*slant*sin(t*4.14)+n*(lift*sin(2.38*t)-.007)
                        rows.append((pos,y*width,wt,dye*(.51+.66*sin(t*2.31))))
                    idx=self.strip('pulled_loop',rows)
                else:
                    run=r(.064,.158);lift=r(.023,.064);width=r(.007,.016)
                    idx=self.strip('raised_warp' if warp else 'raised_weft',[
                        (p-n*.005,y*width,wt,dye*.46),
                        (p+n*lift+x*run*.49,y*width*.97,wt,dye),
                        (p+x*run+n*r(.006,.021),y*width*.34,wt,dye*.89)])
                self.anchor.append((idx,idx+1,tri,coeff))
        assert len(self.faces)<120000,len(self.faces)

    def check(self,obj):
        scene=bpy.context.scene;rig=obj.parent
        def pose(o):
            now=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
            xyz=np.empty((len(o.data.vertices),3),'f')
            now.data.vertices.foreach_get('co',xyz.ravel())
            assert np.isfinite(xyz).all()
            return xyz
        left,right,ids,w=map(np.array,zip(*self.anchor))
        drift={}
        rig.data.pose_position='POSE'
        for a in bpy.data.actions:
            if not a.name.startswith('A_Rigger_') or '.' in a.name:continue
            rig.animation_data.action=a
            worst=0.
            for frame in np.linspace(*a.frame_range,6):
                scene.frame_set(round(frame));bpy.context.view_layer.update()
                skin=pose(self.ob);mesh=pose(obj)
                center=(mesh[left]+mesh[right])*.5
                goal=(skin[ids]*w[:,:,None]).sum(1)
                worst=max(worst,float(np.linalg.norm(goal-center,axis=1).max()))
            drift[a.name]=worst
        rig.data.pose_position='REST'
        assert len(drift)>=5 and max(drift.values())<.035,drift
        return drift


def produce(ed):
    f=source(ed)
    ref=f.ob;rig=ref.parent
    assert rig.name=='Armature' and len(rig.data.bones)==64
    assert abs(bpy.context.scene.unit_settings.scale_length-.01)<1e-6
    rig.hide_set(False);ref.hide_set(False)
    f.seams();f.distress()
    print('Built Thread',ed,len(f.faces),f.count,flush=True)
    assert np.isrealobj(f.col) and np.isfinite(f.col).all()
    obj=f.mesh()
    obj.name=obj.data.name=NAME
    drift=f.check(obj)
    bpy.context.scene.frame_set(1)
    out=R/'Art/Player/Patina'/ed
    out.mkdir(exist_ok=True,parents=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj,rig):o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    dst=out/(NAME+'.fbx')
    bpy.ops.export_scene.fbx(filepath=str(dst),check_existing=False,use_selection=True,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',axis_forward='Y',axis_up='Z',
        object_types={'ARMATURE','MESH'},primary_bone_axis='Y',secondary_bone_axis='X',
        add_leaf_bones=False,use_armature_deform_only=True,armature_nodetype='NULL',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,use_tspace=True,
        prioritize_active_color=True,colors_type='SRGB',embed_textures=False,path_mode='STRIP',bake_anim=False)

    meta=dict(vertices=len(obj.data.vertices),triangles=len(obj.data.polygons),slots=['Thread'],bones=len(rig.data.bones),
              strands=f.count,max_root_distance_cm=drift,anchors=len(f.anchor),sha256=sha(dst),coat_sha256=f.coat_sha)
    print('THREAD PASS',ed,meta,flush=True)
    roundtrip(ed,meta)
    (out/'Thread.json').write_text(json.dumps(meta,indent=2))

def roundtrip(ed,meta):
    out=R/'Art/Player/Patina'/ed
    src=R/'Art/Player/Loom'/ed/'SK_Rigger_LoomCoat.fbx'

    assert sha(src)==meta['coat_sha256']
    assert sha(out/(NAME+'.fbx'))==meta['sha256']
    binds={}
    for name,path in [('livery',src),('fiber',out/(NAME+'.fbx'))]:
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
            assert len(mesh.data.vertices)==meta['vertices']
            tex=np.empty((len(mesh.data.loops),2),'f')
            mesh.data.uv_layers.active.data.foreach_get('uv',tex.ravel())
            du,dv=np.diff(tex.reshape(-1,3,2),axis=1).transpose(1,0,2)
            assert np.min(np.abs(du[:,0]*dv[:,1]-du[:,1]*dv[:,0]))>.000001
            rgb=np.empty((len(mesh.data.color_attributes[0].data),4),'f')
            mesh.data.color_attributes[0].data.foreach_get('color',rgb.ravel())
            assert np.isfinite(rgb).all() and np.min(rgb[:,:3].std(axis=0))>.025
            meta['validated_uv_triangles']=len(du)
    assert set(binds['fiber'])==set(binds['livery'])
    err=max(np.abs(binds['fiber'][k]-binds['livery'][k]).max() for k in binds['fiber'])
    assert err<.0001
    meta['max_bind_error']=float(err)
    print('THREAD ROUNDTRIP PASS',ed,'max bind difference',err,flush=True)


def proof(ed):
    from mathutils import Vector as V
    out=R/'Art/Player/Loom'/ed
    bpy.ops.wm.open_mainfile(filepath=str(R/'Previews/Iris'/ed/'Livery.blend'),load_ui=False)
    scene=bpy.context.scene
    for ob in list(scene.objects):
        if ob.type not in ('LIGHT','CAMERA'):bpy.data.objects.remove(ob,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for file in (out/'SK_Rigger_LoomCoat.fbx',out/'SK_Fiber.fbx',R/'Art/Player/Patina'/ed/(NAME+'.fbx')):
        bpy.ops.import_scene.fbx(filepath=str(file),use_anim=False,colors_type='SRGB')
    assert len([ob for ob in scene.objects if ob.type=='MESH'])==3
    for ob in scene.objects:
        if ob.type!='MESH':continue
        print(ob.name,ob.matrix_world,ob.dimensions)
        for mat in ob.data.materials:
            key=mat.name.split('.')[0]
            if not mat.use_nodes:mat.use_nodes=True
            g=mat.node_tree;g.nodes.clear()
            def node(t):return g.nodes.new('ShaderNode'+t)
            link=g.links.new
            outmat=node('OutputMaterial')
            bs=node('BsdfPrincipled')
            link(bs.outputs[0],outmat.inputs['Surface'])
            dye=node('VertexColor')
            dye.layer_name=ob.data.color_attributes[0].name
            albedo=dye.outputs[0]
            if key in ('Twill','Leather'):
                pattern='Weft' if key=='Twill' else 'Grain'
                def texture(tag):
                    nd=node('TexImage')
                    nd.image=bpy.data.images.load(str(out.parent/(pattern+tag+'.png')),check_existing=True)
                    if tag!='Base':nd.image.colorspace_settings.name='Non-Color'
                    return nd.outputs[0]
                def product(a,b):
                    mix=node('MixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
                    link(a,mix.inputs[1]);link(b,mix.inputs[2])
                    return mix.outputs[0]
                masks=node('SeparateColor');link(texture('Masks'),masks.inputs[0])
                albedo=product(product(albedo,texture('Base')),masks.outputs[0])
                link(masks.outputs[1],bs.inputs['Roughness']);link(masks.outputs[2],bs.inputs['Metallic'])
                # The authoring PNGs store DirectX tangent Y. Cycles consumes positive Y.
                split=node('SeparateColor');link(texture('Normal'),split.inputs[0])
                neg=node('Math');neg.operation='SUBTRACT';neg.inputs[0].default_value=1
                link(split.outputs[1],neg.inputs[1])
                join=node('CombineColor')
                for k,src in enumerate([split.outputs[0],neg.outputs[0],split.outputs[2]]):link(src,join.inputs[k])
                norm=node('NormalMap');link(join.outputs[0],norm.inputs['Color'])
                link(norm.outputs[0],bs.inputs['Normal'])
            else:
                bs.inputs['Roughness'].default_value=.34 if key=='Brass' else .71
                bs.inputs['Metallic'].default_value=.83 if key=='Brass' else 0.
            link(albedo,bs.inputs['Base Color'])
    camera=scene.camera
    camera.data.type='ORTHO';camera.data.ortho_scale=23.
    target=V((-.75,-13.7,151.6))
    camera.location=V((0,-69,161))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=1152;scene.render.resolution_y=640;scene.render.resolution_percentage=100
    scene.cycles.samples=6;scene.cycles.max_bounces=3
    SCRATCH.mkdir(exist_ok=True,parents=True)
    for stage in ('Before','After'):
        scene.objects[NAME].hide_render=stage=='Before'
        scene.render.filepath=str(SCRATCH/(ed+stage+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    editions=[s for s in args if s in ('Brine','Marl')] or ['Brine','Marl']
    for ed in editions:
        if '--check' in args:roundtrip(ed,json.loads((R/'Art/Player/Patina'/ed/'Thread.json').read_text()))
        elif '--only-render' not in args:produce(ed)
    if '--render' in args or '--only-render' in args:
        for ed in editions:proof(ed)

