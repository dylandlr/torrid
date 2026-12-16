"""Fitted brass storm collar hardware for the Loom coats. Units are cm."""
from pathlib import Path
from math import sin,cos,pi,tau,sqrt,atan2
import sys
import bpy,bmesh,numpy as np
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
def read(ed):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(ROOT/'Art/Player/Loom'/ed/'SK_Rigger_LoomCoat.fbx'),use_anim=False,colors_type='SRGB')
    return next(o for o in bpy.context.scene.objects if o.type=='MESH')

# Values are linear reflectance. The imported FBX stores sRGB loop bytes.
BRONZE=(.315,.127,.034)
BRASS=(.61,.316,.097)
HIGH=(.865,.607,.246)
TIN=(.73,.642,.438)
SHADOW=(.062,.026,.009)
OXIDE=(.044,.104,.086)
OCEAN=(.024,.229,.221)
DEEP=(.012,.051,.055)

def tint(c,v):
    return tuple(x*v for x in c)

def srgb(c):
    return tuple(min(1.,12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055) for x in c)+(1.,)

def ortho(n):
    x=V((1,0,0))
    a=(x-x.dot(n)*n).normalized()
    return a,n.cross(a)

class Forge:
    def __init__(self,bm):
        self.bm=bm
        self.uv=bm.loops.layers.uv['Atlas']
        self.base=bm.loops.layers.color['Base']
        self.deform=bm.verts.layers.deform.active
        self.added=[]
        self.color={}
        self.w=None

    def point(self,p,c):
        v=self.bm.verts.new(p)
        for k,value in self.w.items():
            v[self.deform][k]=value
        self.color[v]=srgb(c)
        return v

    def skin(self,q,uv,slot=2):
        for pick in ((0,1,2),(0,2,3)) if len(q)==4 else ((0,1,2),):
            f=self.bm.faces.new([q[i] for i in pick])
            f.smooth=True
            f.material_index=slot
            for i,loop in zip(pick,f.loops):
                s,t=uv[i]
                loop[self.uv].uv=(.365+s/12.,.671+t/12.)
                loop[self.base]=self.color[q[i]]
            self.added.append(f)

    def press(self,p,n,r,profile,m,phase=0):
        """Lathe section, outside toward center. Develop sidewalls by arc
        length. Cut a separate flat chart for each broad annular face."""
        a,b=ortho(n)
        rings=[]
        distance=0.
        for k,(d,h,c,cut) in enumerate(profile):
            verts=[]
            for j in range(m):
                u=tau*j/m
                # Cold-work chatter follows the tool over both bevels. The
                # cut sequence indexes each notch into the recessed shoulder.
                nick=max(0.,cos((16 if m>=64 else 8)*u+phase*.1))**2 if cut else 0.
                beat=.52*cos(9*u+phase)+.31*sin(17*u+2.1*phase)+.17*sin(13*u-2*phase)
                rr=d*(1.+.005*beat)-nick*cut*.032
                z=h+.0048*beat*d-.019*nick*cut
                co=p+r*(n*z+(a*cos(u)+b*sin(u))*rr)
                verts.append(self.point(co,tint(c,(1+.086*beat)*(1-.58*nick*cut))))
            if rings:
                od,oh,_,_=profile[k-1]
                ds=r*sqrt((d-od)**2+(h-oh)**2)
                for j in range(m):
                    l=(j+1)%m
                    if abs(od-d)>.91*abs(h-oh):
                        uv=[(r*rad*cos(tau*i/m),r*rad*sin(tau*i/m)) for rad,i in ((od,j),(od,l),(d,l),(d,j))]
                    else:
                        step=.5*tau*r*(d+od)/m
                        uv=[(step*j,distance),(step*(j+1),distance),(step*(j+1),distance+ds),(step*j,distance+ds)]
                    self.skin([rings[-1][j],rings[-1][l],verts[l],verts[j]],uv)
                distance+=ds
            rings.append(verts)
        center=self.point(p+n*r*h,c)
        for j in range(m):
            l=(j+1)%m
            self.skin([verts[j],verts[l],center],[(r*d*cos(tau*i/m),r*d*sin(tau*i/m)) for i in (j,l)]+[(0.,0.)])

    def sweep(self,path,up,section,closed=True):
        """Sweep a beveled cross-section along an open or closed centerline."""
        rows=[]
        arc=[0.]
        perimeter=[0.]
        for j,item in enumerate(section):
            du=item[0]-section[j-1][0]
            dv=item[1]-section[j-1][1]
            perimeter.append(perimeter[-1]+sqrt(du*du+dv*dv))
        for j,p in enumerate(path):
            prv=path[j-1] if j or closed else p
            nxt=path[(j+1)%len(path)] if j+1<len(path) or closed else p
            tangent=(nxt-prv).normalized()
            normal=up[j] if isinstance(up,list) else up
            width=normal.cross(tangent).normalized()
            normal=tangent.cross(width)
            # Beaten faces carry subtle high spots along their exposed rim.
            impact=.056*sin(5.71*j)+.042*cos(1.03*j)
            rows.append([self.point(p+width*u+normal*(v*(1+.073*impact)),tint(c,1.+impact)) for u,v,c in section])
            arc.append(arc[-1]+(p-path[j-1]).length)
        for j,row in enumerate(rows):
            if j==0 and not closed:
                continue
            for k in range(len(section)):
                self.skin([rows[j-1][k-1],rows[j-1][k],row[k],row[k-1]],
                          [(arc[j],perimeter[k]),(arc[j],perimeter[k+1]),(arc[j+1],perimeter[k+1]),(arc[j+1],perimeter[k])])

    def wire(self,path,up,r,c,m=8,closed=True):
        self.sweep(path,up,[(r*cos(j*tau/m),r*sin(j*tau/m),c) for j in range(m)],closed)

    def emblem(self,p,a,b,n,r,brine):
        # Inlaid compass rose for the pilot and a cut, four-lobed eddy for
        # the water engineer. A narrow raised lip catches raking highlights.
        front=[]
        for i in range(32):
            t=tau*i/32
            if brine:
                x=[.493,.247,.157,.205,.37,.205,.157,.247][i%8]
                t+=.02
            else:
                x=.36+.122*cos(t*4+.28)+.018*sin(t*8)
                t+=.18*sin(4*t+.28)
            front.append((x*cos(t),x*sin(t)))
        mid=self.point(p+n*(r*.569),HIGH if brine else OCEAN)
        prev=None
        for scale,h,col in ((1.,.436,SHADOW),(.92,.485,TIN),(.81,.495,HIGH),(.66,.49,BRASS if brine else DEEP)):
            ring=[self.point(p+r*(a*x*scale+b*y*scale+n*h),col) for x,y in front]
            uv=[(r*x*scale,r*y*scale) for x,y in front]
            for i in range(len(ring)):
                if prev:
                    self.skin([prev[i-1],prev[i],ring[i],ring[i-1]],[old[i-1],old[i],uv[i],uv[i-1]])
            prev,old=ring,uv
        for j in range(len(ring)):
            self.skin([ring[j-1],ring[j],mid],[uv[j-1],uv[j],(0.,0.)])

    def stud(self,p,n,r,brine,hero,index):
        a,b=ortho(n)
        # Roll-formed backing flange, burnished fillet, indexed flutes and
        # dark undercut. The rear edge disappears into the leather.
        profile=[(1.079,-.241,SHADOW,0),(1.108,.024,BRONZE,0),(1.096,.082,HIGH,0),
                 (1.042,.106,BRONZE,0),(.977,.115,SHADOW,0),(.945,.179,BRONZE,0),
                 (.967,.278,BRASS,0),(.939,.347,HIGH,0),(.893,.373,BRASS,0),
                 (.805,.375,BRASS,1),(.759,.382,BRONZE,0),(.743,.405,HIGH,0),
                 (.693,.408,HIGH,0),(.664,.359,SHADOW,0),(.605,.364,OXIDE if not brine else BRONZE,0)]
        if hero:
            profile.extend([(.582,.418,TIN,0),(.532,.454,HIGH,0),(.502,.455,SHADOW if brine else DEEP,0),
                            (.415,.457,BRONZE if brine else OCEAN,0),(.106,.465,SHADOW if brine else DEEP,0)])
        else:
            profile.extend([(.541,.442,HIGH,0),(.403,.473,BRASS,0),(.111,.495,BRASS,0)])
        self.press(p,n,r,profile,96 if hero else 32,index*.63)
        if hero:
            self.emblem(p,a,b,n,r,brine)
        else:
            axis=a*cos(.46+index*.28)+b*sin(.46+index*.28)
            self.wire([p+r*(n*(.478-.183*v*v)+axis*v) for v in (-.36,-.30,0.,.30,.36)],n,.049*r,SHADOW,8,False)


    def buckle(self,grid):
        # Develop the frame on the actual bound leather rather than a plane.
        # Inverse offsets on the two panel skins supply the local radial axis.
        def sample(u,v,depth=0.):
            x,y=44*u,7*v
            i,j=min(int(x),43),min(int(y),6)
            s,t=x-i,y-j
            pair=(1-s)*((1-t)*grid[:,i,j]+t*grid[:,i,j+1])+s*((1-t)*grid[:,i+1,j]+t*grid[:,i+1,j+1])
            n=V(pair[0]-pair[1]).normalized()
            return V(pair[0])+n*depth,n

        # The underside of an offset frame sits on the rolled leather edge.
        # Fillets, a shallow dark chase and two worn lips share one section.
        profile=[(-.209,-.092,BRONZE),(-.18,-.167,SHADOW),(.143,-.167,SHADOW),
                 (.202,-.125,BRONZE),(.213,.081,BRASS),(.187,.148,HIGH),
                 (.121,.166,HIGH),(.1,.115,SHADOW),(.063,.137,BRONZE),
                 (-.014,.158,BRASS),(-.099,.148,BRASS),(-.132,.182,HIGH),
                 (-.179,.181,HIGH),(-.216,.122,BRONZE)]
        # Wind CCW from the lower right corner. A generous inside fillet
        # avoids offset-curve foldovers and makes the corners castable.
        centers=[(1.455,-1.038),(1.455,1.038),(-1.455,1.038),(-1.455,-1.038)]
        path=[]
        for i,(x,y) in enumerate(centers):
            for j in range(9):
                a=.5*pi*(i-1+j/8)
                path.append((x+.45*cos(a),y+.45*sin(a)))
            dx,dy=centers[(i+1)%4]
            x0,y0=path[-1]
            for j in range(1,13):
                path.append((x0+(dx-x)*j/13,y0+(dy-y)*j/13))
        def local(x,y,z=.239):
            return sample(.466+x*.242/3.81,.50+y/2.976,z)
        frame=[local(x,y) for x,y in path]
        self.sweep(*map(list,zip(*frame)),profile)
        # Two isolated eyelets in the leather provide adjustment positions.
        for u in (.196,.265):
            p,n=sample(u,.5)
            self.press(p,n,.268,[(1.,-.085,SHADOW,0),(1.,.115,BRONZE,0),(.92,.247,HIGH,0),
                                (.68,.268,BRASS,0),(.575,.182,SHADOW,0),(.425,.076,SHADOW,0)],32)
        # A barrel hinge and polished keeper, bound to the chest like the
        # strap, carry the pin over the center and into the far-side notch.
        for x,r,h in ((-1.905,.293,.43),(1.905,.268,.36)):
            p,n=local(x,0.)
            axis=(local(x,.42)[0]-local(x,-.42)[0]).normalized()
            for radius,offset,length,col in [(r,0.,h,BRASS),(r+.022,-h+.065,.052,HIGH),
                                              (r+.022,h-.065,.052,HIGH),(r+.013,h-.17,.025,SHADOW),
                                              (r+.013,-h+.17,.025,SHADOW)]:
                A=axis.cross(n).normalized()
                B=axis.cross(A)
                section=[(-length,-.075,SHADOW),(-length,.0,BRONZE),(-length*.78,.019,col),
                         (length*.78,.019,col),(length,.0,HIGH),(length,-.075,SHADOW)]
                ring=[p+axis*offset+radius*(A*cos(tau*j/28)+B*sin(tau*j/28)) for j in range(28)]
                self.sweep(ring,axis,[(-dy,-dx,col) for dx,dy,col in section])
        tongue=[(-.111,-.073,BRONZE),(.114,-.073,BRONZE),(.137,-.023,HIGH),
                (.125,.048,HIGH),(.071,.090,BRASS),(.0,.11,HIGH),(-.078,.082,BRASS),
                (-.131,.047,HIGH),(-.135,-.024,BRONZE)]
        pin=[]
        for j in range(33):
            t=j/32
            x=-1.905+3.86*t
            d=.445+.14*sin(pi*t)+.13*t
            pin.append(local(x,.013*sin(pi*t),d))
        self.sweep(*map(list,zip(*pin)),tongue,False)
        # Subtle incised herringbone ticks flank the bridge. Each line
        # returns below the face of the chased brass at both ends.
        for side in (-1,1):
            for j in range(-5,6):
                x=.218*j
                start=local(x-.044,side*1.565,.370)[0]
                stop=local(x+.044,side*1.403,.371)[0]
                middle,n=local(x,side*1.483,.391)
                self.wire([start,middle,stop],n,.022,SHADOW,6,False)

    def chain(self,anchors):
        # Two studs on the swept tab are linked by a short safety chain.
        # The path follows the convex collar and drops under its own weight.
        (p,n,r),(q,w,s)=anchors
        v=(q-p).normalized()
        def anchor(center,normal,radius,direction):
            radial=(direction-direction.dot(normal)*normal).normalized()
            root=center+radial*radius*.975+normal*.314
            eye=[root+.141*(radial*cos(tau*j/32)+normal*sin(tau*j/32)) for j in range(32)]
            self.wire(eye,normal.cross(radial),.043,BRASS,10)
            return center+radial*radius*1.133+normal*.347
        first=anchor(p,n,r,v)
        last=anchor(q,w,s,-v)
        def at(t):
            radial=n.lerp(w,t).normalized()
            return first.lerp(last,t)+(radial*.261+V((0,0,-.332)))*4*t*(1-t)
        count=11
        step=(last-first).length/(count-1)
        # Alternating planes let the two narrow link ends actually interlock.
        for i in range(count):
            t=i/(count-1)
            p=at(t)
            axis=(at(t+.012)-at(t-.012)).normalized()
            tangent=n.lerp(w,t).cross(axis).normalized()
            angle=(i%2)*pi*.5+.26+.071*sin(i*2.14)
            across=tangent*cos(angle)+axis.cross(tangent)*sin(angle)
            up=axis.cross(across)
            path=[p+axis*(step*.706*cos(j*tau/24))+across*(.118*sin(j*tau/24)) for j in range(24)]
            self.wire(path,up,.033,BRASS if i%2 else HIGH,8)

def install(ob,ed):
    """Replace only the old slotted fastener islands, preserving garment data."""
    if ed not in ('Brine','Marl'):
        raise ValueError(ed)
    brine=ed=='Brine'
    mesh=ob.data
    m0=len(mesh.vertices)
    f0=len(mesh.polygons)
    # Loom emits each fastener as eight twenty-vertex rings plus a separate
    # screw groove. Verify the surrounding mesh before altering the islands.
    if m0!=(43404 if brine else 48050):
        raise ValueError('Expected original SK_Rigger_LoomCoat geometry')
    assert mesh.materials[2].name.split('.')[0]=='Brass'
    assert mesh.color_attributes['Base'].domain=='CORNER'
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    verts=list(bm.verts)
    forge=Forge(bm)
    roots=[10242,10414,13100,13272]
    starts=roots+[i+(13652 if brine else 13756) for i in roots]
    collar=42496 if brine else 47706
    starts.extend(collar+172*i for i in range(3 if brine else 2))
    remove=set()
    anchors=[]
    chest=ob.vertex_groups['chest'].index
    for k,start in enumerate(starts):
        vs=verts[start:start+172]
        assert {f.material_index for v in vs for f in v.link_faces}=={1,2}
        remove.update(vs)
        rings=np.array([v.co[:] for v in vs[:160]]).reshape((8,20,3))
        centers=rings.mean(axis=1)
        axis=V(centers[-1]-centers[0])
        r=axis.length/.70
        n=axis.normalized()
        p=V(centers[0])+n*(.23*r)
        assert .35<r<.83 and abs(np.linalg.norm(rings[0,0]-centers[0])-1.12*r)<.001
        # Rigid fittings follow the mean bind at their root. This avoids
        # flattening the medallions as the clavicle or upper arm rotates.
        groups={}
        for v in vs[:20]:
            for key,w in v[forge.deform].items():
                groups[key]=groups.get(key,0.)+w/20.
        assert abs(sum(groups.values())-1.)<.0001
        forge.w=groups
        if start>=collar:
            assert groups[chest]>.999
            anchors.append((p,n,r))
        forge.stud(p,n,r,brine,start>=collar,k)

    forge.w={chest:1.}
    if brine:
        # The latch panel ends just before two rows of 21 stitches.
        outer=collar-2*21*4*4-2*45*8
        grid=np.array([v.co[:] for v in verts[outer:outer+720]],float).reshape(2,45,8,3)
        assert np.max(abs(np.linalg.norm(grid[0]-grid[1],axis=2)-.23))<.001
        remove.update(verts[collar+3*172:])
        forge.buckle(grid)
    else:
        forge.chain(anchors)
    assert all(all(w in remove for w in f.verts) for v in remove for f in v.link_faces)
    bmesh.ops.delete(bm,geom=list(remove),context='VERTS')
    assert all(f.is_valid and f.calc_area()>1.e-7 for f in forge.added)
    assert all(len(v[forge.deform])>0 for v in forge.color)
    count=len(forge.added)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.calc_tangents()
    return dict(studs=len(starts),collar_studs=len(anchors),chain_links=0 if brine else 11,
                barrel_hinges=2 if brine else 0,uv_tile_cm=12,
                new_triangles=count,net_triangles=len(mesh.polygons)-f0,triangles=len(mesh.polygons),
                new_vertices=len(mesh.vertices)-m0+len(remove),vertices=len(mesh.vertices))


def light(scene,at,offset,power,size,color):
    bpy.ops.object.light_add(type='AREA',location=at+V(offset))
    light=bpy.context.object
    light.rotation_euler=(at-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=power
    light.data.size=size
    light.data.color=color

def test(ed):
    dest=ROOT/'Saved/Patina/Metal'
    dest.mkdir(parents=True,exist_ok=True)
    ob=read(ed)
    scene=bpy.context.scene
    rig=ob.parent
    rig.data.pose_position='REST'
    # Preview in mesh-local centimeters without changing the source bind.
    rig.matrix_world=ob.matrix_world.inverted()@rig.matrix_world
    bpy.context.view_layer.update()

    ob.hide_set(False)
    for i,mat in enumerate(ob.data.materials):
        if not mat.use_nodes:
            mat.use_nodes=True
        tree=mat.node_tree
        shader=tree.nodes.get('Principled BSDF')
        shader.inputs['Metallic'].default_value=.86 if i==2 else 0.
        shader.inputs['Roughness'].default_value=(.7,.46,.29,.67)[i]
        node=tree.nodes.new('ShaderNodeVertexColor')
        node.layer_name='Base'
        tree.links.new(node.outputs[0],shader.inputs['Base Color'])
    at=V((-1 if ed=='Brine' else -6,-13.,152.28))
    bpy.ops.object.camera_add(location=at+V((0.,-80.,5.)))
    cam=scene.camera=bpy.context.object
    cam.data.type='ORTHO'
    cam.data.ortho_scale=19. if ed=='Brine' else 14.
    cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
    light(scene,at,(-18,-23,22),42000,18,(1.,.86,.70))
    light(scene,at,(41,-3,12),36000,21,(.84,.92,1.))
    light(scene,at,(-3,-28,-10),9600,7,(.89,.95,1.))
    scene.world=bpy.data.worlds.new('BrassLab')
    scene.world.color=(.235,.24,.26)
    scene.view_settings.exposure=-1.5
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.render.resolution_x=1000
    scene.render.resolution_y=464
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    for tag in ('Before','After','Angle'):
        if tag=='Before' and '--before' not in sys.argv:
            continue
        if tag=='After':
            print(ed,install(ob,ed),flush=True)
        if tag=='Angle':
            cam.location=at+V((-39,-65,21))
            cam.rotation_euler=(at-cam.location).to_track_quat('-Z','Y').to_euler()
            cam.data.ortho_scale=14.
        bpy.context.view_layer.update()
        scene.render.filepath=str(dest/(ed+tag+'.png'))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    for ed in ('Brine','Marl'):
        test(ed)

