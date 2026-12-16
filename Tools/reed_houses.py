"""Make the two commission houses for Vey. Run Blender 5.3 --background --factory-startup -P Tools/reed_houses.py
One local metre per unit. Front faces -Y. FBX files contain one unparented static mesh each.
"""
from pathlib import Path
import sys, math, random
from math import sin,cos,pi,tau,radians,sqrt
import numpy as np
import bpy,bmesh
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
out=root/'Art'/'Reeds'
qa=root/'Saved'/'Houses'
if '--revised' in sys.argv:out=qa/'Revised'
for p in (out,qa):p.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.
draft='--draft' in sys.argv
slots='Sand Ivory Ochre Teal Oxide Soot Brass Copper Steel Walnut Linen BlueGlass WarmGlass Glow Jade Red'.split()
(S,I,O,T,R,D,G,C,A,W,L,B,H,F,J,V)=range(len(slots))
colors='CFA376 F2DCB2 CB813D 205B58 883B2B 222931 D79748 AD5F36 464B4D 603527 D9BE91 294955 EEA45C FFD499 50897C 9D2B27'.split()
def color(h):
    return (*[(int(h[i:i+2],16)/255)**2.2 for i in (0,2,4)],1)
mats=[]
for k,(name,tone) in enumerate(zip(slots,colors)):
    m=bpy.data.materials.new(name)
    m.diffuse_color=color(tone)
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=color(tone)
    bs.inputs['Metallic'].default_value=.71 if k in [G,C,A] else .28 if k in [T,J,R,B] else .048
    bs.inputs['Roughness'].default_value=.19 if k in [B,H,F] else .39 if k in [G,C,A,J,T] else .68
    if k in (H,F):
        bs.inputs['Emission Color'].default_value=color(tone)
        bs.inputs['Emission Strength'].default_value=3.2 if k==F else .66
    if k not in (F,H,B):
        family='granite_tile_02' if k in (D,A) else 'lacquered_cherry_wood' if k in (T,W) else 'marble_01' if k in (I,J,G) else 'worn_cracked_plaster'
        n=tree.nodes.new('ShaderNodeTexImage')
        n.image=bpy.data.images.load(str(root/'Art'/(family+'_diff_2k.jpg')),check_existing=True)
        n.location=(-930,210)
        gray=tree.nodes.new('ShaderNodeRGBToBW');gray.location=(-620,240)
        tree.links.new(n.outputs[0],gray.inputs[0])
        curve=tree.nodes.new('ShaderNodeMapRange');curve.location=(-430,235)
        curve.inputs[2].default_value={'granite_tile_02':.25,'lacquered_cherry_wood':.065,'marble_01':.72,'worn_cracked_plaster':.44}[family]
        curve.inputs[3].default_value=.38
        curve.inputs[4].default_value=1.44
        tree.links.new(gray.outputs[0],curve.inputs[0])
        tint=tree.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.location=(-198,212)
        tint.inputs[0].default_value=1
        tint.inputs[1].default_value=color(tone)
        tree.links.new(curve.outputs[0],tint.inputs[2]);tree.links.new(tint.outputs[0],bs.inputs['Base Color'])
    mats.append(m)
fonts=[bpy.data.fonts.load(str(root/'Content/Story'/f)) for f in ('cinzel.ttf','crimsonpro.ttf','ExchangeSans.ttf')]

def begin():
    global verts,faces,inks,phase
    verts=[];faces=[];inks=[];phase=[]
    basis()
def basis(x=0,y=0,t=0):
    global ox,oy,cs,sn
    ox,oy,cs,sn=x,y,cos(t),sin(t)
def put(m,pts,fs):
    offset=len(verts)
    verts.extend((ox+x*cs-y*sn,oy+x*sn+y*cs,max(z,0.)) for x,y,z in pts)
    faces.extend(tuple(offset+i for i in f) for f in fs)
    inks.extend([m]*len(fs))
    phase.extend([((offset*37%173)/173,(offset*91%239)/239)]*len(fs))
def section(m,rings):
    n=len(rings[0])
    fs=[tuple(reversed(range(n))),tuple(range(n*(len(rings)-1),n*len(rings)))]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            fs.append((a,b,b+n,a+n))
    put(m,[p for ring in rings for p in ring],fs)
def box(m,x,y,z,w,d,h,b=0):
    assert min(w,d,h)>0,(m,x,y,z,w,d,h)
    b=min(b,.21*min(w,d,h))
    w*=.5;d*=.5;h*=.5
    if b<.001:
        section(m,[[(x-w,y-d,k),(x+w,y-d,k),(x+w,y+d,k),(x-w,y+d,k)] for k in (z-h,z+h)])
        return
    def ring(u,v,k,a):
        return [(x+i,y+j,k) for i,j in [(-u+a,-v),(u-a,-v),(u,-v+a),(u,v-a),(u-a,v),(-u+a,v),(-u,v-a),(-u,-v+a)]]
    section(m,[ring(w-b,d-b,z-h,.4*b),ring(w,d,z-h+b,b),ring(w,d,z+h-b,b),ring(w-b,d-b,z+h,.4*b)])
def rod(m,a,b,r,n=10,q=None):
    a,b=Vector(a),Vector(b)
    w=(b-a).normalized()
    u=w.cross(Vector((1,0,0)) if abs(w.x)<.7 else Vector((0,1,0))).normalized()
    v=w.cross(u)
    loop=[cos(i*tau/n)*u+sin(i*tau/n)*v for i in range(n)]
    section(m,[[a+r*t for t in loop],[b+(q if q is not None else r)*t for t in loop]])
def col(m,x,y,z,r,h,n=12,q=None):rod(m,(x,y,z),(x,y,z+h),r,n,q)
def disc(m,x,y,z,r,d,n=24):rod(m,(x,y,z),(x,y-d,z),r,n)
def arc(m,x,y,z,r,th,a=0,b=tau,n=28):
    # Extruded trapezoidal stone or metal voussoirs.
    for i in range(n):
        start=a+i*(b-a)/n;end=start+(b-a)/n
        section(m,[[(x+u*cos(t),y-j,z+u*sin(t)) for u,t in ((r-th*.5,start),(r+th*.5,start),(r+th*.5,end),(r-th*.5,end))] for j in (0,th*.8)])
def frame(m,x,y,z,w,h,b,d):
    for s in (-1,1):
        box(m,x+s*(w-b)/2,y,z,b,d,h)
        box(m,x,y,z+s*(h-b)/2,w-2*b,d,b)
def title(word,m,x,y,z,w,h,face=0):
    c=bpy.data.curves.new(word,'FONT')
    c.body=word;c.font=fonts[face];c.size=1
    c.align_x='CENTER';c.align_y='CENTER'
    c.extrude=.007;c.resolution_u=5
    o=bpy.data.objects.new(word,c);scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    mesh=o.to_mesh()
    coords=[v.co.copy() for v in mesh.vertices]
    x0=min(v.x for v in coords);x1=max(v.x for v in coords)
    z0=min(v.y for v in coords);z1=max(v.y for v in coords)
    scale=min(w/(x1-x0),h/(z1-z0))
    # Only the extruded rim encodes the actual glyph contours. Rebuild
    # caps from those constraints to avoid coincident side and fill vertices.
    from mathutils.geometry import delaunay_2d_cdt
    pts=[Vector(((v.x-(x0+x1)*.5)*scale,(v.y-(z0+z1)*.5)*scale)) for v in coords]
    lines=[]
    for f in mesh.polygons:
        if f.normal.z:continue
        ids=tuple(k for k in f.vertices if coords[k].z>0)
        if len(ids)==2:lines.append(ids)
    edges=[(pts[a].x,pts[a].y,pts[b].x,pts[b].y) for a,b in lines]
    pts,_,tri,*_=delaunay_2d_cdt(pts,lines,[],1,.000075,False)
    caps=[];rim=set()
    for a,b,d in tri:
        # Discard hairline specks that produce zero corner weights in MikkTSpace.
        l=sorted((pts[i]-pts[j]).length for i,j in ((a,b),(b,d),(d,a)))
        ar=abs((pts[b]-pts[a]).cross(pts[d]-pts[a]))
        if ar<max(1e-7,.0012*l[1]*l[2]):continue
        center=(pts[a]+pts[b]+pts[d])/3
        u,v=center
        if sum((j>v)!=(l>v) and i+(v-j)*(k-i)/(l-j)>u for i,j,k,l in edges)%2==0:continue
        caps.append((a,b,d))
        for i,j in ((a,b),(b,d),(d,a)):
            if (j,i) in rim:rim.remove((j,i))
            else:rim.add((i,j))
    assert caps,word
    # Split touching contours into separate closed shells before extrusion.
    for p in {i for i,j in rim if sum(a==i for a,b in rim)>1}:
        links={k for k,t in enumerate(caps) if p in t}
        while links:
            group={links.pop()}
            while True:
                near={v for i in group for v in caps[i]}-{p}
                more={i for i in links if near.intersection(caps[i])}
                if not more:break
                group.update(more);links-=more
            if links:
                for i in group:caps[i]=tuple(len(pts) if v==p else v for v in caps[i])
                pts.append(pts[p].copy())
    sides={(a,b) for t in caps for a,b in zip(t,t[1:]+t[:1])}
    rim={(a,b) for a,b in sides if (b,a) not in sides}
    used=sorted(set(i for t in caps for i in t))
    lookup={k:i for i,k in enumerate(used)}
    n=len(used)
    hull=[tuple(lookup[i] for i in t) for t in caps]
    hull.extend(tuple(n+lookup[i] for i in reversed(t)) for t in caps)
    hull.extend((b,a,a+n,b+n) for i,j in sorted(rim) for a,b in [(lookup[i],lookup[j])])
    put(m,[(x+pts[i].x,y-depth,z+pts[i].y) for depth in (.007,-.007) for i in used],hull)
    o.to_mesh_clear()
    bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(c)
def finish(name):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    for m in mats:mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',np.asarray(inks,dtype=np.int32))
    mesh.update()
    # Project each polygon onto its principal tangent plane. Keep one repeat
    # per metre, packing common integer offsets per polygon near zero.
    uv=mesh.uv_layers.new(name='UV0')
    for f in mesh.polygons:
        n=f.normal
        a=max(range(3),key=lambda k:abs(n[k]))
        if a==0:i,j=1,2
        elif a==1:i,j=0,2
        else:i,j=0,1
        flip=1 if (n[a]>=0)==(a!=1) else -1
        u,v=phase[f.index]
        coords=[mesh.vertices[k].co for k in f.vertices]
        du=u-round((min(p[i] for p in coords)+max(p[i] for p in coords))*flip*.5+u)
        dv=v-round((min(p[j] for p in coords)+max(p[j] for p in coords))*.5+v)
        for p,idx in zip(coords,f.loop_indices):
            uv.data[idx].uv=(p[i]*flip+du,p[j]+dv)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    small=[f for f in bm.faces if f.calc_area()<1e-11]
    if small:bmesh.ops.delete(bm,geom=small,context='FACES_ONLY')
    print('bad edges',sum(not e.is_manifold for e in bm.edges),'normal mismatch',sum(not e.is_contiguous for e in bm.edges if e.is_manifold),flush=True)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    # Preserve orientation in binary16 on both sides of FBX's V flip.
    # Slightly increase the UV area only for vulnerable serif triangles.
    uv=np.empty(len(mesh.loops)*2,'f')
    mesh.uv_layers[0].data.foreach_get('uv',uv)
    tri=uv.reshape(-1,3,2)
    def unsafe(t):
        def det(p):
            a,b=(p[:,1]-p[:,0]),(p[:,2]-p[:,0])
            return a[:,0]*b[:,1]-a[:,1]*b[:,0]
        h=lambda p:p.astype('e').astype('f')
        flip=np.array((0.,1.),'f')
        return (det(t)<1e-8)|(det(h(t))<1e-8)|(det(flip-h(flip-t))<1e-8)
    idx=np.flatnonzero(unsafe(tri))
    # Nudge one corner in the direction of increasing signed area.
    for step in [1/32768,1/16384,1/8192,1/4096,1/2048,1/1024,1/512]:
        if not len(idx):break
        for i in range(3):
            for j in range(2):
                for sign in (-1,1):
                    trial=tri[idx].copy()
                    trial[:,i,j]+=sign*step
                    good=~unsafe(trial)
                    tri[idx[good]]=trial[good]
                    idx=idx[~good]
    if len(idx):print('Unsafe UV',tri[idx][:3],flush=True)
    assert not len(idx)
    mesh.uv_layers[0].data.foreach_set('uv',uv)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
    validate(obj)
    mesh.calc_tangents()
    tans=np.empty(len(mesh.loops)*3,'f')
    mesh.loops.foreach_get('tangent',tans)
    print('Tangent min',np.linalg.norm(tans.reshape(-1,3),axis=1).min(),flush=True)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},
      axis_forward='Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',global_scale=1.,
      use_mesh_modifiers=False,mesh_smooth_type='FACE',use_tspace=True,bake_anim=False,embed_textures=False,path_mode='RELATIVE')
    return obj

def validate(obj):
    mesh=obj.data
    xyz=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
    lo,hi=xyz.min(0),xyz.max(0)
    print(obj.name,len(mesh.polygons),'triangles',lo,hi,'bottom front',xyz[xyz[:,2]<2.5,1].min(),flush=True)
    assert lo[0]>-5.401 and hi[0]<5.401 and hi[1]<10.801 and lo[2]>=-.001
    assert xyz[xyz[:,2]<2.5,1].min()>=-.3501
    assert list(m.name for m in mesh.materials)==slots
    mesh.calc_loop_triangles()
    idx=np.empty(len(mesh.loop_triangles)*3,'i');mesh.loop_triangles.foreach_get('loops',idx)
    uv=np.empty(len(mesh.loops)*2,'f');mesh.uv_layers[0].data.foreach_get('uv',uv)
    t=uv.reshape(-1,2)[idx].reshape(-1,3,2)
    e=t[:,1]-t[:,0];f=t[:,2]-t[:,0]
    area=e[:,0]*f[:,1]-e[:,1]*f[:,0]
    assert np.isfinite(t).all()
    print('UV area minimum',abs(area).min(),'zero',sum(area==0),flush=True)
    assert not np.any(area==0)

def wheel(x,y,z,r,teeth=0):
    arc(C,x,y,z,r,.11*r,n=32)
    arc(G,x,y-.047*r,z,r*.863,.042*r,n=32)
    disc(A,x,y+.043*r,z,r*.23,.233*r)
    disc(G,x,y-.193*r,z,r*.142,.075*r,12)
    for k in range(8):
        t=k*pi/4
        rod(G,(x,y-.053*r,z),(x+.926*r*cos(t),y-.053*r,z+.926*r*sin(t)),.035*r,8)
    for k in range(teeth):
        t=k*tau/teeth
        rod(C,(x+.997*r*cos(t),y-.042*r,z+.997*r*sin(t)),(x+1.094*r*cos(t),y-.042*r,z+1.094*r*sin(t)),.047*r,6)
def lantern(x,z):
    box(D,x,-.098,z,.143,.167,.71,.013)
    box(F,x,-.208,z,.19,.167,.466,.016)
    for s in (-1,1):
        box(G,x+s*.094,-.287,z,.022,.045,.461)
        box(C,x,-.209,z+s*.244,.234,.231,.061,.011)
    col(D,x,-.207,z+.27,.134,.113,8,.046)
def threshold(orr):
    # The leaf pair is centered on the exact surveyed interaction point.
    paint=T if orr else R
    for s in (-1,1):
        x=s*.477
        box(W,x,.066,1.314,.952,.112,2.628,.024)
        frame(G if orr else A,x,-.011,1.31,.86,2.521,.034,.044)
        box(B,x,-.045,1.586,.763,.037,1.674,.007)
        frame(paint,x,-.063,1.591,.791,1.713,.049,.048)
        for j in (-1,1):
            box(C,x+.141*j,-.081,1.588,.026,.042,1.61)
            box(G,x,-.078,1.608+.483*j,.706,.061,.023)
        box(paint,x,-.032,.406,.763,.062,.539,.014)
        frame(C,x,-.085,.411,.671,.462,.042,.029)
        box(G,x,-.069,.088,.871,.037,.085)
        for h in (.964,1.322):
            disc(C,s*.132,-.082,h,.08,.033,16)
            disc(G,s*.132,-.115,h,.037,.091,12)
        col(G,s*.132,-.204,.911,.026,.464)
        box(A,s*1.107,0,1.365,.303,.319,2.73,.029)
        box(G,s*1.082,-.176,1.339,.048,.059,2.641)
        for h in (.169,2.399,2.611):
            box(paint,1.121*s,-.066,h,.359,.321,.176,.019)
            box(G,1.121*s,-.072,h+.084,.38,.351,.032)
        lantern(1.317*s,1.99)
    box(S,0,-.082,.035,2.175,.483,.07,.011)
    box(G,0,-.31,.073,2.143,.029,.013)
    box(paint,0,-.078,2.534,.991,.119,.218,.021)
    title('EXCHANGE' if orr else 'WORKS',I,0,-.149,2.535,.848,.114,2)
def casement(x,y,z,w,h,seed,tall=False,close=False):
    # Deep glass with lights, linen shades, paper stacks and pots silhouetted.
    rng=random.Random(900+seed)
    m=W if tall else T
    glass=H if seed%9 in (2,4,6) else B
    box(D,x,y-.028,z,w,.068,h)
    box(glass,x,y-.072,z,w-.114,.036,h-.145)
    frame(m,x,y-.106,z,w,h,.067,.057)
    box(A if tall else I,x,y-.094,z-h/2-.046,w+.086,.169,.099,.011)
    box(C if tall else O,x,y-.087,z+h/2+.042,w+.069,.156,.092)
    box(A if tall else G,x,y-.118,z,w*.029,.044,h-.106)
    box(A if tall else G,x,y-.121,z+.197*h,w-.094,.046,.038)
    if seed%4 in (0,3):
        for k in range(3+seed%5):
            box(J if not tall else A,x,y-.131,z+h*.46-.103*k,w-.157,.084,.069)
    elif seed%3:
        for s in (-1,1):
            box(L if seed%2 else R,x+w*.36*s,y-.107,z,.117*w,.029,h-.205)
            box(C,x+w*.36*s,y-.137,z-.242,.153*w,.042,.053)
    if close:
        sill=z-h*.5+.036
        if seed%3==0:
            for j in range(5):
                k=x-.265+j*.111; hh=rng.uniform(.126,.32)
                box([R,I,W,T,A][j],k,y-.148,sill+hh*.5,.098,.093,hh)
                box(G,k,y-.195,sill+.074,.088,.014,.013)
        elif seed%3==1:
            col(J,x-.137,y-.108,sill,.083,.193,9,.108)
            for n in (-1,0,1):
                rod(C,(x-.137,y-.129,sill+.125),(x-.119+.108*n,y-.116,sill+.35+.121*(n==0)),.011,6)
        else:
            rod(D,(x+.152,y-.146,z+.453),(x+.152,y-.146,z+.132),.012,6)
            col(F,x+.152,y-.145,z+.019,.113,.129,10,.043)
def wrap(z0,width,front,back,m,trim):
    height=3.6
    box(m,0,(back+front)*.5,z0+height*.5,width,back-front,height,.039)
    box(trim,0,(back+front)*.5,z0+3.468,width+.136,back-front+.137,.189,.029)
    box(I if m!=R else C,0,(back+front)*.5,z0+3.591,width+.186,back-front+.158,.046,.012)
def returns(floor,front,back,x0,x1,tall):
    # Long returns with staggered windows, paired vent stacks and rear delivery.
    w=x1-x0; mid=(x1+x0)*.5
    for i in range(3):
        dest=[(x1,(front+back)*.5,pi/2),(mid,back,pi),(x0,(front+back)*.5,-pi/2)][i]
        basis(*dest)
        length=w if i==1 else back-front
        z=floor*3.6
        count=int((length-.52)/1.88)
        for j in range(count):
            x=(j+.5-count*.5)*((length-.46)/count)
            seed=43*floor+11*i+j+(10 if tall else 0)
            if i==1 and floor==0 and j==count//2:
                box(D,x,-.056,1.323,1.38,.096,2.65)
                for k in range(12):box(W,x,-.12,.177+k*.209,1.264,.083,.184)
                box(G,x,-.147,.915,.273,.033,.068)
            elif seed%11==2:
                box(D,x,-.068,z+1.773,1.04,.089,1.61)
                for k in range(8):box(A if tall else T,x,-.127,z+1.113+k*.184,1.03,.087,.094)
            else:
                casement(x,0,z+1.79,1.094 if tall else 1.283,1.733 if tall else 1.974,seed,tall)
        for s in (-1,1):
            box(A if tall else S,s*(length*.5-.133),-.036,z+1.757,.19,.156,3.494,.013)
        if length>6:
            x=-(count*.5-1)*((length-.46)/count)
            col(C,x,-.097,z,.069,3.6)
            for h in (.394,2.46):col(G,x,-.097,z+h,.089,.095)
    basis()

def rail(x,y,z,w):
    for h in (.071,.792):
        box(A,x,y,z+h,w,.068,.082)
    box(C,x,y,z+.878,w+.086,.089,.061,.011)
    n=max(4,round(w/.211))
    for j in range(n+1):
        k=x+(j/n-.5)*w
        box(D,k,y,z+.43,.033,.041,.783)
        if j%3==0:box(G,k,y-.018,z+.496,.068,.057,.113)
def fanlight(x,y,z,r,m):
    disc(B,x,y,z,r,.059,32)
    arc(m,x,y-.069,z,r,.102,0,pi,18)
    arc(G,x,y-.129,z,r-.118,.035,0,pi,18)
    for j in range(1,6):
        t=j*pi/6
        rod(G,(x,y-.125,z),(x+(r-.116)*cos(t),y-.125,z+(r-.116)*sin(t)),.017,6)
    box(T,x,y-.116,z,2*r+.064,.094,.057)
def shade(x,y,z,w,m1,m2,outreach):
    n=max(5,int(w/.245))
    for j in range(n):
        xx=x+w*((j+.5)/n-.5)
        # A closed sail panel, chine and vertical folded hem.
        span=w/n;rise=.359
        m=m2 if j%4==1 else m1
        section(m, [[(xx-span/2,y-outreach,z-rise+t),(xx+span/2,y-outreach,z-rise+t),
                     (xx+span/2,y,z+t),(xx-span/2,y,z+t)] for t in (0,.035)])
        box(m,xx,y-outreach,z-rise-.062,span-.004,.035,.142)
        box(G,xx,y-outreach-.016,z-rise-.112,span-.004,.015,.015)
    for s in (-1,1):
        rod(C,(x+s*w*.479,y,z-.765),(x+s*w*.479,y-outreach,z-rise-.028),.026)
    rod(G,(x-.5*w-.038,y-outreach,z-rise),(x+.5*w+.038,y-outreach,z-rise),.024)
def podium(x,y,z,r):
    col(A,x,y,z,r,.242,20)
    col(C,x,y,z+.223,r*.968,.099,20)
    col(T,x,y,z+.308,r*.851,.578,20)
    for j in range(16):
        t=j*tau/16
        col(G,x+r*.848*cos(t),y+r*.848*sin(t),z+.333,.022,.548,8)
    col(G,x,y,z+.857,r*.944,.097,20)
def dome(x,y,z,r):
    podium(x,y,z,r)
    rings=[(.943,.967),(1.057,.947),(1.263,.879),(1.637,.704),(1.874,.509),(2.064,.299),(2.141,.173)]
    for k in range(len(rings)-1):
        h,a=rings[k];t,b=rings[k+1]
        col(T,x,y,z+h,r*a,t-h,24,r*b)
        for j in range(12):
            ca,si=cos(j*pi/6),sin(j*pi/6)
            rod(C,(x+r*a*ca,y+r*a*si,z+h),(x+r*b*ca,y+r*b*si,z+t),.023,7)
    col(G,x,y,z+2.133,r*.224,.137,16)
    col(A,x,y,z+2.26,r*.198,.303,16)
    col(G,x,y,z+2.556,.193,.447,10,.018)

def orr():
    begin()
    # A high east counting room sits over a shaded public ledger terrace.
    wrap(0,10.414,.11,10.596,O,T)
    wrap(3.6,10.414,.283,10.596,S,I)
    for s in (-1,1):box(I,3.29*s,5.4,.219,4.22,10.8,.438,.038)
    # Door threshold interrupts the base course.
    returns(0,.11,10.596,-5.207,5.207,False)
    returns(1,.283,10.596,-5.207,5.207,False)
    for k in (-1,1):
        for j in range(8):
            x=k*(1.555+.472*j)
            for i in range(5):
                box((T,J,T,O,T,T,T,J)[(j+2*i)%8],x,-.012,.081+.154*i,.458,.099,.143,.008)
        for j in range(2):
            x=k*(2.321+j*1.847)
            box(T,x,.062,1.653,1.764,.102,1.841,.028)
            box(H if j else B,x,-.037,1.641,1.599,.105,1.69)
            frame(G,x,-.109,1.647,1.631,1.77,.021,.049)
            for h in (1.793,2.179):box(T,x,-.122,h,1.566,.057,.047)
            for s in (-1,1):
                box(C,x+.486*s,-.128,1.63,.037,.044,1.679)
            for n in range(9):
                q=x+.15*(n-4)
                box(T,q,-.097,2.334,.049,.059,.213,.009)
            box(I,x,-.067,.792,1.773,.342,.103,.019)
            box(C,x,-.166,.865,1.671,.136,.048)
            if k>0:
                # Sealed bond bundles with a cross strap, registration block, wax dot.
                for n in range(3):
                    q=x+.451*(n-1);h=(2+(j+n)%3)
                    for a in range(h):
                        box(L,q,-.124,.932+a*.073,.381,.175,.069,.006)
                    box(C,q,-.216,.887+h*.036,.055,.017,h*.072)
                    disc(R,q,-.224,.911+h*.036,.046,.012,9)
                box(T,x,-.246,1.242,1.177,.074,.163,.012)
                title('INSURED' if j else 'RECEIPTS',I,x,-.292,1.244,1.074,.111,2)
            else:
                for n in range(3):
                    q=x+.391*(n-1);h=.316+.19*(1-n%2)
                    col(J,q,-.155,.92,.116,h,14,.103)
                    col(G,q,-.155,.905,.127,.047,14)
                    col(G,q,-.155,.881+h,.113,.051)
                    col(I,q,-.155,.924+h,.092,.078,10,.046)
                    col(C,q,-.155,1.+h,.054,.059)
        for x in (3.232,5.085):
            box(I,k*x,.018,1.396,.204,.233,2.792,.018)
            box(T,k*x,-.113,1.734,.088,.049,1.491)
            for z in (.741,2.548):
                box(G,k*x,-.061,z,.239,.224,.078,.009)
    threshold(True)
    # Shadow canopy, gold-leaf board and hand-balanced scale.
    box(T,0,-.382,3.092,10.632,1.232,.899,.029)
    box(C,0,-.437,2.588,10.71,1.311,.102,.017)
    box(G,0,-.477,3.531,10.722,1.338,.084,.009)
    for i in range(-15,16):box(W,i*.334,-.435,2.542,.056,1.081,.069)
    frame(G,0,-1.022,3.076,10.441,.802,.054,.062)
    frame(J,0,-1.039,3.076,10.221,.646,.018,.041)
    title('Orr & Finch',I,0,-1.092,3.065,5.44,.486,0)
    for s in (-1,1):
        box(G,2.779*s,-1.071,3.064,.034,.044,.612)
        title('WATER' if s<0 else 'BONDS',L,3.932*s,-1.078,3.061,1.683,.221,2)
        for h in (2.885,3.239):box(G,3.924*s,-1.073,h,1.747,.014,.016)
        for x in (1.342,5.094):
            rod(C,(x*s,-.107,2.515),(x*s,-1.036,2.721),.041)
        shade(3.196*s,-.069,5.984,3.571,T,L,.748)
    for i in range(-2,3):
        x=i*1.912
        fanlight(x,.198,5.793,.841,I)
        casement(x,.14,4.968,1.644,1.707,14+i,False,True)
        for j in (-1,1):
            box(O,x+j*.856,.102,4.927,.077,.147,1.758)
        box(I,x,.091,4.019,1.84,.472,.108,.017)
    for i in range(6):
        x=(i-2.5)*1.914
        col(I,x,.109,3.664,.107,2.063,12,.089)
        for z in (3.639,5.679):col(G,x,.109,z,.134,.089,12)
    # Eighteen assay tiles and copper balances.
    for i in range(36):
        box(T if i%3 else J,(i-17.5)*.287,.144,6.903,.279,.142,.218,.012)
        if i%2==0:disc(G,(i-17.5)*.287,.063,6.902,.047,.025,8)
    box(W,0,-.472,3.617,2.678,1.18,.22,.018)
    col(G,0,-.893,3.727,.11,1.48,16,.053)
    disc(G,0,-.963,4.799,.14,.089,16)
    rod(G,(-1.06,-1.021,4.794),(1.06,-1.021,4.794),.043)
    for s in (-1,1):
        x=.849*s
        for t in (-1,1):
            rod(G,(x,-1.041,4.789),(x+.294*t,-1.03,4.178),.011,8)
        col(C,x,-1.034,4.071,.094,.113,20,.317)
        col(G,x,-1.034,4.184,.321,.027,20)
        col(I,x,-1.034,4.211,.284,.014,20)
    col(G,0,-.893,5.169,.168,.266,12,.012)
    # Recess the third storey toward one boundary, leaving room for steam drums.
    box(O,1.219,6.021,8.968,7.865,9.044,3.561,.044)
    box(T,1.219,5.991,10.724,8.187,9.292,.221,.032)
    box(G,1.219,5.981,10.862,8.241,9.377,.077,.014)
    returns(2,1.499,10.543,-2.7135,5.1515,False)
    for i in range(4):
        x=-1.453+i*1.803
        casement(x,1.496,8.872,1.328,2.144,90+i,False,True)
        for j in range(4):
            box(T,x,1.31,9.906-.109*j,1.522,.139,.062)
    shade(.999,1.316,10.352,7.58,L,J,1.168)
    rail(0,.298,7.217,10.196)
    for j in (-1,1):
        basis(5.047*j,.996,pi*.5)
        rail(0,0,7.213,1.486)
        basis()
    for j in range(3):
        x=-3.899;y=1.66+j*2.591
        podium(x,y,7.194,.884)
        col(C,x,y,8.139,.81,1.143,20,.657)
        col(G,x,y,9.271,.681,.087,20)
        col(T,x,y,9.354,.666,.513,20,.191)
        rod(C,(x,y,9.84),(-2.221,y,9.84),.134,12)
    dome(2.25,4.383,10.886,2.243)
    for x in (-1.562,4.482):
        podium(x,8.373,10.882,.477)
        col(C,x,8.373,11.817,.283,.849,16)
        col(G,x,8.373,12.643,.344,.108,16)
    return finish('SM_Orr')

def reeds():
    begin()
    for f in range(5):
        wrap(f*3.6,10.414,.128,10.596,R,D)
        returns(f,.128,10.596,-5.207,5.207,True)
    for s in (-1,1):
        box(A,s*3.27,5.4,.244,4.26,10.8,.488,.037)
        # Beveled window housings over two different repair benches.
        x=s*3.168
        box(D,x,.041,1.527,3.356,.146,2.162,.032)
        box(J if s>0 else B,x,-.045,1.644,3.179,.059,1.829)
        frame(C,x,-.112,1.619,3.286,1.944,.092,.088)
        for j in range(-3,4):
            box(H,x+.429*j,-.107,2.351,.369,.039,.239)
        box(A,x,-.151,2.193,3.11,.066,.061)
        for j in range(-2,3):
            box(D,x+j*.567,-.088,1.484,.029,.071,1.316)
        box(C,x,-.098,.636,3.412,.409,.143,.021)
        for j in range(8):
            box(S if j%3==0 else R,x+(j-3.5)*.394,-.021,.327,.367,.159,.376,.014)
        if s<0:
            for j in (-1,0,1):
                q=x+.807*j
                col(C,q,-.18,.728,.16,.674+.28*(j==0),14)
                for z in (.792,1.193):col(G,q,-.18,z,.166,.035,14)
                col(G,q,-.193,1.297,.026,.523)
                disc(I,q,-.227,1.863,.151,.043)
                arc(G,q,-.278,1.863,.161,.027,n=18)
                rod(D,(q,-.295,1.863),(q+.089*j,-.295,1.968),.012,6)
        else:
            wheel(x-.483,-.175,1.419,.598,24)
            wheel(x+.411,-.196,1.682,.301,16)
            wheel(x+.931,-.192,1.194,.348,16)
        thresholdX=1.482*s
        box(A,thresholdX,-.008,1.38,.239,.349,2.76,.017)
        for j in range(6):disc(G,thresholdX,-.187,.199+j*.42,.033,.027,8)
    threshold(False)
    # Short gold script on a lacquer sign and a stepped vent roof.
    box(A,0,-.163,3.097,10.694,.782,.902,.027)
    box(R,0,-.553,3.083,7.186,.197,.877,.023)
    frame(C,0,-.669,3.083,7.084,.783,.058,.049)
    title('Nine Reeds',I,0,-.714,3.091,5.618,.617,1)
    for s in (-1,1):
        title('PUMPS' if s<0 else 'REPAIRS',F,s*4.394,-.602,3.092,1.324,.197,2)
        for h in (2.851,3.341):box(C,s*4.398,-.586,h,1.249,.086,.039)
        box(G,5.111*s,-.292,3.888,.106,1.428,.108)
        rod(A,(5.111*s,-.066,4.678),(5.111*s,-.965,3.94),.041)
    for j in range(26):
        box(A if j%3 else C,(j-12.5)*.409,-.427,3.614,.357,1.287,.111)
    for f in range(1,5):
        z=f*3.6
        for i in range(4):
            x=(i-1.5)*2.197
            casement(x,.094,z+1.747,1.573,2.093,179+7*f+i,True,True)
            box(D,x,-.114,z+2.883,1.81,.444,.089,.012)
            for j in range(-2,3):box(C,x+.30*j,-.119,z+2.934,.044,.423,.021)
            if (f+i)%3==0:
                shade(x,-.035,z+2.794,1.668,V,L,.491)
            elif f<4:
                box(A,x,-.141,z+.622,1.804,.639,.109)
                rail(x,-.431,z+.681,1.729)
                for j in (-1,1):rod(D,(x+.726*j,.026,z+.237),(x+.726*j,-.363,z+.589),.037)
        for i in range(-2,3):
            x=i*2.199
            box(A,x,.02,z+1.832,.228,.322,3.552,.023)
            box(C,x,-.149,z+1.803,.062,.042,3.22)
            for h in (.215,3.316):box(D,x,-.057,z+h,.386,.338,.139,.018)
        for j in range(21):
            box(W,(j-10)*.404,.02,z+3.197,.376,.226,.206)
            box(C,(j-10)*.404,-.096,z+3.197,.107,.029,.081)
    # Hot and cold header risers along the full five-floor face.
    for s in (-1,1):
        for i in (0,1):
            x=s*(4.697+i*.327);r=.096+.025*i
            col(C if i else T,x,-.125,.159,r,18.269,16)
            for h in range(11):
                col(G if h%2 else A,x,-.125,.311+h*1.701,r+.024,.104,16)
            rod(C,(x,-.125,18.377),(x,2.981,18.377),r)
    # A double-sided street blade hung by the balance shop.
    for h in (5.164,10.784):
        box(A,4.786,-1.071,h,.099,2.198,.146)
        rod(C,(4.786,.032,h+.729),(4.786,-2.044,h),.035)
    box(D,4.786,-1.278,7.986,.193,1.211,5.458,.041)
    for s in (-1,1):
        basis(4.786,-1.278,s*pi*.5)
        box(R,0,-.108,7.979,1.138,.037,5.333)
        frame(G,0,-.142,7.979,1.057,5.219,.038,.059)
        for j,t in enumerate('REEDS'):title(t,I,0,-.191,9.517-j*.754,.622,.592,2)
        title('IX',G,0,-.194,5.796,.563,.401,0)
    basis()
    # Roof pressure drum with independent toothed drive and bell governor.
    rail(-2.589,.105,18.037,4.84)
    box(A,1.282,2.451,18.223,5.679,4.733,.388,.073)
    for x in (-.099,2.641):
        col(C,x,2.333,18.407,1.198,2.744,24)
        for z in (18.476,19.731,21.004):col(G,x,2.333,z,1.279,.138,24)
        col(T,x,2.333,21.142,1.231,.772,24,.356)
        col(A,x,2.333,21.903,.363,.721,16)
        col(G,x,2.333,22.594,.48,.123,16)
        for s in (-1,1):
            box(A,x+.853*s,.46,19.781,.217,.321,3.388,.028)
            rod(A,(x+.853*s,.46,21.41),(x+.853*s,1.98,18.453),.091,10)
    box(D,1.277,.394,20.063,5.05,.457,.206,.043)
    wheel(.76,-.056,20.213,1.364,32)
    wheel(2.805,-.067,20.613,.641,19)
    for k in range(9):
        x=-4.384+k*.308;h=1.821+.351*(k%5)+.098*k
        col(A,x,1.518,18.028,.127,h,12)
        col(C,x,1.518,18.032+h,.146,.241,12,.096)
        col(G,x,1.518,18.269+h,.127,.041,12)
    for x in (-3.866,.417,3.642):podium(x,7.243,18.019,1.006)
    return finish('SM_Reeds')

obj1=orr()
obj2=reeds()
obj1.location.x=-5.6
obj2.location.x=5.6
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Houses.blend'),compress=True,relative_remap=True)
