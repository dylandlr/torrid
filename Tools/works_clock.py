"""Wet-service movements. Dimensions in units of the cartridge radius, +Z up.

Run blender -b --factory-startup --python-exit-code 1 -P Tools/works_clock.py
to exercise all mechanisms. No file I/O unless the caller saves the scene.
"""
from math import pi, tau, sin, cos, acos, atan2, tan
import bpy
import bmesh
from mathutils import Vector

# Pair of tooth counts, number of spokes, eccentric radius fraction on
# the winding arbor, accent, number of preload turns, handedness of spokes.
SPECS = {
    'Dew':    (20,20,5,.39,'jade',7, 1),   # metering pump
    'Sweep':  (27,18,6,.47,'copper',5,-1), # quick return
    'Porter': (18,36,8,.43,'ruby',8, 0),   # lifting screw
    'Mole':   (36,18,4,.45,'steel',6, 1),  # percussion cam
}

def tooth_profile(n):
    """Pitch module 1, 20 degree pressure angle, relieved root & backlash."""
    r = n*.5
    base, tip, root = r*cos(pi/9), r+.92, r-1.19
    def half(q):
        alpha = acos(min(1.,base/q))
        return pi/(2*n)+tan(pi/9)-pi/9-(tan(alpha)-alpha)-.019/r
    for j in range(n):
        a = tau*j/n
        yield a-pi/n,root
        yield a-half(base)-.06/r,root
        for k in range(5):
            q = base+(tip-base)*k/4
            yield a-half(q),q
        for k in reversed(range(5)):
            q = base+(tip-base)*k/4
            yield a+half(q),q
        yield a+half(base)+.06/r,root

G,S,I,R,J,C = 'brass','steel','iron','ruby','jade','copper'
KEYS = (G,S,I,R,J,C)
Y = (0.,1.,0.)
Z = (0.,0.,1.)

class Casting:
    """One unscaled mesh per rigid body. Fillets are real geometry for export."""
    def __init__(self, name, parent, centre, radius, materials, origin):
        self.name,self.parent,self.centre,self.r,self.materials = name,parent,centre,radius,materials
        self.origin = Vector(origin)
        self.vertices,self.faces,self.indices,self.smoothed = [],[],[],[]
    def loft(self, colour, stations, closed=False, smooth=()):
        start = len(self.vertices)
        count, sides = len(stations), len(stations[0])
        self.vertices.extend(p for row in stations for p in row)
        for j in range(count if closed else count-1):
            a,b = start+j*sides, start+((j+1)%count)*sides
            for k in range(sides):
                l = (k+1)%sides
                self.faces.append((a+k,a+l,b+l,b+k))
                self.smoothed.append(k in smooth)
        if not closed:
            self.faces.extend([tuple(start+k for k in range(sides)),tuple(start+count*sides-1-k for k in range(sides))])
            self.smoothed.extend([False,False])
        self.indices.extend([KEYS.index(colour)]*(len(self.faces)-len(self.indices)))
    def band(self, c, x,y,z, outer, inner, width, n=44, bevel=.005, axis=Y):
        b = min(bevel,(outer-inner)*.26,width*.25)
        w = width*.5
        profile = [(outer-b,-w),(outer,b-w),(outer,w-b),(outer-b,w),
                   (inner+b,w),(inner,w-b),(inner,b-w),(inner+b,-w)] if b else [
                   (outer,-w),(outer,w),(inner,w),(inner,-w)]
        def pos(a,q,d):
            if axis == Z:return (x+q*cos(a),y+q*sin(a),z+d)
            return (x+q*cos(a),y+d,z+q*sin(a))
        self.loft(c,[[pos(tau*i/n,q,d) for q,d in profile] for i in range(n)],True,(1,5) if b else (0,2))
    def pin(self, c, x,y,z, radius, length, n=20, axis=Y, bevel=0.):
        w,b = length*.5,min(bevel,radius*.25,length*.23)
        def pos(a,q,d):
            if axis==Z:return (x+q*cos(a),y+q*sin(a),z+d)
            return (x+q*cos(a),y+d,z+q*sin(a))
        profile = [(radius-b,-w),(radius,b-w),(radius,w-b),(radius-b,w)] if b else [(radius,-w),(radius,w)]
        self.loft(c,[[pos(tau*i/n,q,d) for i in range(n)] for q,d in profile])
    def bridge(self, colour, points, y, depth, bevel=.006):
        """Sequence of (x,z,orientation of transverse axis,full width)."""
        stations = []
        for x,z,a,width in points:
            h,w = depth*.5,width*.5
            b = min(.45*w,.45*h,bevel)
            section = [(b-w,-h),(w-b,-h),(w,b-h),(w,h-b),(w-b,h),(b-w,h),(-w,h-b),(-w,b-h)] if b else [
                (-w,-h),(w,-h),(w,h),(-w,h)]
            stations.append([(x+u*cos(a),y+v,z+u*sin(a)) for u,v in section])
        self.loft(colour,stations)
    def bar(self,c,x,z,xx,zz,y,width,depth,b=.006):
        a = atan2(zz-z,xx-x)+pi*.5
        self.bridge(c,[(x,z,a,width),(xx,zz,a,width)],y,depth,b)
    def jewel(self,x,y,z,r,c=R):
        self.pin(I,x,y,z,r,.020,16,bevel=.003)
        self.band(G,x,y-.009,z,r*.93,r*.598,.011,16,0)
        self.pin(c,x,y-.015,z,r*.605,.018,10,bevel=.004)
    def finish(self):
        v = [tuple((Vector(p)-self.origin)*self.r) for p in self.vertices]
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(v,[],self.faces)
        for key in KEYS:mesh.materials.append(self.materials[key])
        mesh.polygons.foreach_set('material_index',self.indices)
        mesh.polygons.foreach_set('use_smooth',self.smoothed)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        ob = bpy.data.objects.new(self.name,mesh)
        self.parent.users_collection[0].objects.link(ob)
        ob.parent = self.parent
        ob.location = Vector(self.centre)+self.r*self.origin
        return ob

def wheel(g,n,x,z,phase,module,arms,c,direction):
    # Real helical-looking curved spokes on a spur wheel. The angle of the
    # rim profile is independent of the spoke orientation and crank phase.
    r = n*module*.5
    rim = r-2.46*module
    width = .056
    b = .0033
    rows = []
    for a,q in tooth_profile(n):
        u,v = cos(a+phase),sin(a+phase)
        q *= module
        rows.append([(x+h*u,y,z+h*v) for h,y in (
            (q-b,-width),(q,b-width),(q,width-b),(q-b,width),
            (rim,width),(rim,-width))])
    g.loft(c,rows,True,(4,))
    g.band(G if c==C else C,x,-.059,z,rim+.025,rim+.009,.008,n*3,0)
    g.band(c,x,-.056,z,rim+.009,rim-.003,.018,n*3,0)
    for j in range(arms):
        a = tau*j/arms
        path = []
        for k in range(8):
            t = k/7.
            d = .045+(rim-.039)*t
            angle = a+direction*.25*sin(pi*t)
            w = (.067 if direction else .091)*(.62+1.25*(t-.47)**2)
            path.append((x+d*cos(angle),z+d*sin(angle),angle+pi/2,w))
        g.bridge(c,path,-.002,.078)
        if not direction:
            g.bridge(I,[(u,v,a,w*.4) for u,v,a,w in path[1:-1]],-.041,.006,.0)
        g.pin(S,x+(rim+.017)*cos(a),-.067,z+(rim+.017)*sin(a),.009,.011,9)
    g.pin(c,x,.0,z,.088,.138,36,bevel=.008)
    g.pin(S,x,.056,z,.041,.425,24,bevel=.004)
    g.band(I,x,-.076,z,.076,.043,.017,28)
    g.band(G,x,-.09,z,.065,.041,.021,28)
    g.jewel(x,-.158,z,.041)
def rear_supports(cage,code):
    """Seat four posts against the actual stationary interior of this casting.

    The tips are broad flanged cups with tapered crowns. Fit each one to the
    first wall it reaches. The same immutable cartridge mesh carries them all.
    """
    from mathutils.bvhtree import BVHTree
    hull = bpy.context.scene.objects.get(code+' / shell')
    if hull is None:return [] # Standalone movement without a donor casing.
    bpy.context.view_layer.update()
    matrix = cage.parent.matrix_world.inverted()@hull.matrix_world
    p = [(matrix@v.co-Vector(cage.centre))/cage.r for v in hull.data.vertices]
    shell = BVHTree.FromPolygons(p,[t.vertices[:] for t in hull.data.loop_triangles],all_triangles=True)
    lengths = []
    for j in (0,2,3,5):
        angle = pi/6+j*pi/3
        x,z = .93*cos(angle),.93*sin(angle)
        # Cast a ray through the collar; the centre of the far wall sets
        # an upper bound. Test the entire column against the triangulation.
        _,_,hit,length = shell.ray_cast((x,.502,z),Y)
        assert hit is not None and .15<length<2.,(code,j,length)
        n = 18
        def cup(end):
            profile = [(.032,.496),(.032,end-.082),(.051,end-.048),
                       (.051,end-.018),(.042,end-.009),(.012,end)]
            return [[(x+rad*cos(tau*k/n),h,z+rad*sin(tau*k/n)) for k in range(n)] for rad,h in profile]
        hi = .502+length+.022
        lo = .61
        # A small relief protects against FP rounding during export.
        for _ in range(16):
            end = (lo+hi)*.5
            rows = cup(end)
            rows[2]=[(x+.054*cos(tau*k/n),end-.0575,z+.054*sin(tau*k/n)) for k in range(n)]
            rows.insert(3,[(x+.054*cos(tau*k/n),end-.0405,z+.054*sin(tau*k/n)) for k in range(n)])
            pts = [point for ring in rows for point in ring]
            faces = [(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k)
                     for i in range(len(rows)-1) for k in range(n)]
            faces.append(tuple(range(len(pts)-n,len(pts))))
            if shell.overlap(BVHTree.FromPolygons(pts,faces)):hi=end
            else:lo=end
        end = lo-.000025/cage.r
        assert .66<end<.502+length+.001,(code,j,end)
        cage.loft(S,cup(end))
        cage.pin(C,x,.532,z,.052,.082,16,bevel=.007)
        cage.pin(G,x,.586,z,.043,.034,6,bevel=.006)
        cage.pin(C,x,end-.049,z,.054,.017,18,bevel=.003)
        lengths.append((end-.502)*cage.r)
    return lengths


def build(code,parent,centre,radius,material_dict,drive):
    """Construct a complete cartridge and return named moving subassemblies.

    Positive t is counter-clockwise looking at the front. Each port's
    angular displacement from home is a multiple of t. All moving meshes
    are siblings. The coil's pitch alone scales along global Z.
    """
    n,m,arms,throw,accent,coils,hand = SPECS[code]
    assert radius>0.
    a,b = .832*n/(n+m), .832*m/(n+m)
    xin,xout,z = -b,a,-.19
    mod = 2*.832/(n+m)
    ratio = n/m
    cr = .4*b
    rod = .544
    crank = a*throw
    pivot = .49 if code=='Mole' else .347 if code=='Porter' else .410
    top = (.585 if code=='Mole' else .62 if code=='Sweep' else .668)
    def part(name,x=0,y=0,z=0):
        return Casting(code+' | '+name,parent,centre,radius,material_dict,(x,y,z))
    # The backplate carries a recessed through bearing for both output
    # shafts. Six bolted posts tie the deep rear shoe to the face bezel.
    cage = part('Cartridge | tie rods & bridge')
    cage.band(I,0,.417,0,.966,.716,.17,72,.017)
    cage.band(C,0,.326,0,.923,.858,.024,72)
    cage.band(G,0,.318,0,.849,.83,.023,72,0)
    cage.band(I,0,.427,0,.729,.355,.091,64,.013)
    cage.band(C,0,.373,0,.602,.554,.020,56,0)
    cage.bar(I,-.862,z,.862,z,.405,.273,.18,.029)
    cage.bar(C,-.835,z,.835,z,.31,.143,.031)
    cage.bar(I,xin,z,xin,pivot,.413,.20,.146,.021)
    cage.bar(I,xout,z,xout,top,.413,.145,.146,.019)
    for x in (xin,xout):
        cage.band(G,x,.388,z,.138,.044,.312,36,.012)
        cage.band(accent,x,.251,z,.146,.10,.043,32,.007)
        cage.band(I,x,.211,z,.094,.044,.082,28)
        cage.band(S,x,.529,z,.105,.044,.046,32)
        cage.band(G,x,.553,z,.084,.048,.021,28)
    cage.band(I,0,-.412,0,.966,.897,.086,80,.014)
    cage.band(G,0,-.454,0,.951,.907,.017,80)
    cage.band(C,0,-.43,0,.906,.887,.032,76,0)
    for j in range(6):
        angle = j*pi/3+pi/6
        x,zs = .93*cos(angle),.93*sin(angle)
        cage.pin(S,1.016*x,0,1.016*zs,.016,.91,16)
        for side in (-1,1):
            cage.pin(C,x,.314*side,zs,.036,.125,16,bevel=.005)
            cage.pin(G,x,.246*side,zs,.036,.016,16)
        cage.pin(G,x,-.466,zs,.044,.044,6,bevel=.008)
        cage.pin(I,x,-.488,zs,.026,.012,14)
        cage.bar(S,x-.019*cos(angle),zs-.019*sin(angle),x+.019*cos(angle),zs+.019*sin(angle),-.495,.006,.008,0)
        for k in range(1,10):
            a0 = angle+k*pi/30
            d = .908 if k==5 else .924
            cage.bar(I,d*cos(a0),d*sin(a0),.946*cos(a0),.946*sin(a0),-.463,.012 if k==5 else .007,.004,0)
    # Rear arbor, balance bridge and the crosshead's paired guides.
    cage.pin(I,xin,.108,pivot,.059,.557,24)
    cage.pin(C,xin,.232,pivot,.092,.125,22,bevel=.009)
    cage.pin(G,xin,-.13,pivot,.072,.084,24,bevel=.007)
    cage.bar(I,xout-.145,top+.019,xout+.145,top+.019,-.193,.071,.145,.012)
    cage.bar(G,xout-.15,top+.019,xout+.15,top+.019,-.265,.045,.023,.006)
    cage.pin(I,xout,.067,top+.019,.034,.522,20)
    for side in (-1,1):
        p = xout+side*.115
        cage.pin(S,p,-.193,(top+.07)/2,.020,top-.064,18,Z)
        for h in ((top+.004,) if code=="Porter" else (.08,top+.004)):
            cage.pin(C,p,-.193,h,.032,.043,18,Z,.005)
            cage.pin(G,p,-.193,h+.019,.033,.014,16,Z)
        cage.pin(accent,p,-.194,top+.066,.029,.029,6,Z,.004)
        cage.jewel(p,-.283,top+.019,.027,accent)
    mounts = rear_supports(cage,code)
    fixed = cage.finish()
    if mounts:fixed["Axial posts (mm)"] = [round(d*1000.,3) for d in mounts]
    # Pin on the input wheel drives the slotted rocker. The pin on the
    # output wheel drives a true fixed-length slider crank.
    ports = []
    for inlet,x,count,ecc,c in [(True,xin,n,crank,G),(False,xout,m,cr,C)]:
        gear = part(('Winding' if inlet else 'Output')+' | %dT'%count,x,0,z)
        phase = 0 if inlet else pi-pi/count
        # Widths, rivets and enamel change by workshop. Each eccentric sits on a spoke.
        wheel(gear,count,x,z,phase,mod,arms if count>18 else min(arms,5),c,hand if inlet else -hand)
        end = -.278 if inlet else -.374
        gear.bar(c,x,z,x+ecc,z,-.081,.063,.047)
        gear.pin(S,x+ecc,(end-.063)/2,z,.019,-end-.063,16)
        gear.pin(G,x+ecc,-.114,z,.035,.031,20,bevel=.004)
        gear.jewel(x+ecc,end,z,.036,accent if inlet else R)
        if inlet:
            # A ridged barrel at the winding end doubles as an inertia mass.
            gear.pin(I,x,.148,z,.209,.036,36,bevel=.008)
            gear.band(C,x,.122,z,.224,.181,.072,36,.009)
            gear.band(G,x,.084,z,.216,.203,.015,36,0)
            gear.pin(S,x,.541,z,.038,.067,12,bevel=.005)
            gear.pin(S,x,.578,z,.054,.021,12,bevel=.004)
        ob = gear.finish()
        drive(ob,'rotation_euler',1,'-t' if inlet else f'{ratio}*t')
        ports.append(ob)
    # Free-running slotted lever and split bimetallic balance. The wrist pin
    # slides in the slot (including across both dead centres) without stretching.
    bal = part('Rocker | split compensation wheel',xin,-.218,pivot)
    bal.band(G,xin,-.228,pivot,.227,.179,.073,48,.007)
    bal.band(I,xin,-.27,pivot,.215,.192,.016,48,0)
    bal.band(C,xin,-.228,pivot,.17,.153,.044,42,0)
    bal.pin(S,xin,-.232,pivot,.063,.115,24,bevel=.009)
    bal.jewel(xin,-.292,pivot,.044,accent)
    for j in range(6):
        angle = j*pi/3+.524
        u,v = cos(angle),sin(angle)
        bal.bar(C,xin+.03*u,pivot+.03*v,xin+.187*u,pivot+.187*v,-.228,.026,.036)
        bal.pin(accent if j%3==0 else S,xin+.204*u,-.284,pivot+.204*v,.017,.024,8,bevel=.003)
    far = z-crank-.042
    near = z+crank+.04
    for side in (-1,1):
        p = xin+side*.037
        bal.bar(S,p,far,p,pivot,-.218,.027,.057)
        bal.bar(G,p,far,p,pivot-.224,-.247,.009,.006,0)
    for h in (far,near):
        bal.bar(C,xin-.05,h,xin+.05,h,-.218,.03,.061)
    bal = bal.finish()
    drive(bal,'rotation_euler',1,f'-atan2({crank}*cos(t),{pivot-z}-{crank}*sin(t))')
    # The crankpin is tracked in the parent's frame. The tilt and height
    # share the same exact slider-crank equation; no keyed interpolation.
    link = part('Connecting rod | nickel',xout,-.317,z)
    link.bridge(S,[(xout,z+h,0,w) for h,w in [(.028,.078),(.09,.048),(rod-.09,.048),(rod-.028,.071)]],-.317,.053)
    link.bar(I,xout,z+.073,xout,z+rod-.073,-.344,.023,.005,0)
    link.bar(G,xout,z+.09,xout,z+rod-.09,-.348,.006,.005,0)
    for h in (z,z+rod):
        link.band(S,xout,-.317,h,.055,.020,.075,24)
        link.band(G,xout,-.357,h,.043,.020,.010,22,0)
    link = link.finish()
    expr = f'{ratio}*t'
    h = f'({z}-{cr}*sin({expr})+sqrt({rod*rod}-{cr*cr}*cos({expr})*cos({expr})))'
    drive(link,'location',0,f'{centre[0]+xout*radius}+{radius*cr}*cos({expr})')
    drive(link,'location',2,f'{centre[2]+z*radius}-{radius*cr}*sin({expr})')
    drive(link,'rotation_euler',1,f'-asin({cr/rod}*cos({expr}))')
    head = part('Crosshead | %s'%code,xout,-.193,0)
    head.bar(accent,xout-.085,0,xout+.085,0,-.193,.078,.088,.009)
    head.pin(C,xout,-.193,.018,.043,.056,18,Z,.004)
    head.pin(S,xout,-.277,0,.019,.196,18)
    head.jewel(xout,-.373,0,.037)
    for side in (-1,1):
        p = xout+side*.115
        head.band(C,p,-.193,0,.039,.022,.086,18,.005,Z)
        for e in (-1,1):
            head.band(G,p,-.193,e*.032,.041,.023,.012,18,0,Z)
    head = head.finish()
    drive(head,'location',2,f'{centre[2]}+{radius}*{h}')
    # Live-pitch spring, anchored at its stationary top seat. The entire
    # body scales only on Z; upper/lower thrust collars retain their shape.
    seat = top-.019
    spring = part('Compression spring | %d turns'%coils,xout,-.193,seat)
    rows = []
    for k in range(coils*24+1):
        a0 = tau*k/24
        rows.append([(xout+(.064+.009*cos(tau*j/7))*cos(a0),-.193+(.064+.009*cos(tau*j/7))*sin(a0),
                      seat-.002-.996*k/(24*coils)+min(.042,(k+.15)/(26*coils),(24*coils-k+.15)/(26*coils))*sin(tau*j/7)) for j in range(7)])
    spring.loft(G if code=='Dew' else S,rows,False,tuple(range(7)))
    spring = spring.finish()
    drive(spring,'scale',2,f'{seat-.047}-{h}')
    return dict(frame=fixed,input=ports[0],output=ports[1],balance=bal,rod=link,head=head,spring=spring)

def _test():
    from mathutils.bvhtree import BVHTree
    from itertools import combinations
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start,scene.frame_end = 0,119
    palette = {G:(.76,.43,.086),S:(.62,.65,.64),I:(.032,.043,.056),R:(.54,.022,.015),J:(.022,.26,.22),C:(.53,.169,.047)}
    mats = {}
    for key,rgb in palette.items():
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        p = mat.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value = (*rgb,1.)
        p.inputs['Roughness'].default_value = .25
        p.inputs['Metallic'].default_value = .55 if key in (J,R) else .83
        mats[key] = mat
    def drive(ob,prop,index,expr):
        d = ob.driver_add(prop,index).driver
        v = d.variables.new()
        v.name = 't'
        v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'SCENE'
        v.targets[0].id = scene
        v.targets[0].data_path = 'frame_current'
        import re
        d.expression = re.sub(r'\bt\b','(t*pi/30)',expr)
        assert d.is_simple_expression,d.expression
    groups = []
    for i,(code,(n,m,arms,throw,*_)) in enumerate(SPECS.items()):
        parent = bpy.data.objects.new(code,None)
        scene.collection.objects.link(parent)
        c = ((i%2-.5)*.47,.02,(.5-i//2)*.47)
        radius = (.260,.162,.154,.251)[i]
        parts = build(code,parent,c,radius,mats,drive)
        groups.append((code,c,radius,parts,n,m,throw))
        tris = 0
        for ob in parts.values():
            assert not ob.data.validate(),ob
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            assert all(e.is_manifold for e in bm.edges),ob
            bm.free()
            tris += len(ob.data.loop_triangles)
        print(code,'triangles',tris,flush=True)
        assert tris<=50000
    initial = {}
    # Triangulated, world-space narrow phase across all seven moving bodies.
    # Sweep the whole four-second interval, including both dead centres.
    for code,c,radius,parts,n,m,throw in groups:
        trees = {}
        for f in range(121):
            scene.frame_set(f)
            for name,ob in parts.items():
                if f and name=='frame':continue
                mesh = ob.data
                trees[name] = BVHTree.FromPolygons(
                    [ob.matrix_world@v.co for v in mesh.vertices],
                    [p.vertices[:] for p in mesh.loop_triangles],all_triangles=True)
            for a,b in combinations(trees,2):
                assert not trees[a].overlap(trees[b]),(code,f,a,b)
        print(code,'motion clearance passed',flush=True)
    for f in range(121):
        scene.frame_set(f)
        t = f*pi/30.
        for code,c,radius,parts,n,m,throw in groups:
            def pos(name,xyz=(0,0,0)):
                return (parts[name].matrix_world@(radius*Vector(xyz))-Vector(c))/radius
            b,a = .832*m/(n+m),.832*n/(n+m)
            assert abs(parts['input'].rotation_euler.y+t)<1.e-5
            assert abs(parts['output'].rotation_euler.y-t*n/m)<1.e-5
            pin = pos('output',(.4*b,-.317,0))
            assert (pin-pos('rod')).length<.00001
            assert (pos('rod',(0,0,.544))-pos('head',(0,-.124,0))).length<.00001
            assert abs(pos('head').z+.047-pos('spring',(0,0,-1)).z)<.00001
            pin = pos('input',(throw*a,-.218,0))
            slide = parts['balance'].matrix_world.inverted()@(Vector(c)+pin*radius)
            assert abs(slide.x)<1.e-5
            for ob in parts.values():
                if f==0:initial[ob.name]=ob.matrix_world.copy()
                if f==120:
                    assert max(abs(x) for row in ob.matrix_world-initial[ob.name] for x in row)<.00001
    print('Four movements pass 121 poses, loop closure, closed volumes and stroke checks.',flush=True)
    scene.frame_set(11)
    return groups

if __name__=='__main__':_test()

