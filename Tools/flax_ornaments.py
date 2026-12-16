"""Re-seat the ceramic drop and join the bail to the ear wire, in cm."""
import bpy,bmesh,numpy as np
from mathutils import Vector as V
from math import sin,cos,tau,pi
def install(face,rig,ed):
    assert ed=='Marl'
    m=face.data
    brass=m.materials.find('Chased');glass=m.materials.find('Faience')
    assert min(brass,glass)>=0
    keys=m.shape_keys.key_blocks
    p=np.empty((len(m.vertices),3),'f');keys[0].data.foreach_get('co',p.ravel())
    tri=np.empty((len(m.polygons),3),'i');m.polygons.foreach_get('vertices',tri.ravel())
    mat=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',mat)
    drop=np.unique(tri[mat==glass]);skin=np.unique(tri[mat==m.materials.find('Head')])
    center=(p[drop].min(0)+p[drop].max(0))*.5
    x,y,z=p[skin].T
    inside=skin[(x>6.27)&(x<8.35)&(y> -2.68)&(y<-.31)&(z>157.38)&(z<159.56)]
    assert len(inside)>0
    delta=np.zeros_like(p)
    # Tuck the photographed bead under the ceramic, taper toward the stem.
    q=p[inside]-center
    strength=np.clip((159.56-p[inside,2])/.42,0,1)
    delta[inside,:2]=-q[:,:2]*(.78*strength[:,None])
    delta[inside,2]=-q[:,2]*.34*strength
    delta[drop]=(p[drop]-center)*(.125,.18,.035)
    t=np.empty_like(p)
    for key in keys:
        key.data.foreach_get('co',t.ravel())
        key.data.foreach_set('co',(t+delta).ravel())
    m.vertices.foreach_set('co',(p+delta).ravel())
    m.update()
    b=bmesh.new();b.from_mesh(m)
    cl=b.verts.layers.float_color['Base'];uv=b.loops.layers.uv.active
    bones=b.verts.layers.deform.active;head=face.vertex_groups['head'].index
    morph=list(b.verts.layers.shape.values());start=len(b.verts);nf=len(b.faces)
    gold=V((.79,.421,.115));edge=V((.975,.712,.37));old=V((.298,.098,.033))
    def vert(q,c):
        v=b.verts.new(q);v[bones][head]=1.
        v[cl]=(*c,1.)
        for layer in morph:v[layer]=v.co
        return v
    def shell(rows,slot,closed):
        n=len(rows);s=len(rows[0])
        for j in range(n if closed else n-1):
            for i in range(s):
                t=(i+1)%s;k=(j+1)%n
                a0=(i/s,j/n);a1=((i+1)/s,j/n);a2=((i+1)/s,(j+1)/n);a3=(i/s,(j+1)/n)
                a,h,r,d=rows[j][i],rows[j][t],rows[k][t],rows[k][i]
                for vs,st in [((a,h,r),(a0,a1,a2)),((a,r,d),(a0,a2,a3))]:
                    f=b.faces.new(vs);f.material_index=slot;f.smooth=True
                    for l,u in zip(f.loops,st):l[uv].uv=u
    def hoop(c,wide,tall,wire,dye,yaw=0.,tilt=0.,twist=0.,flute=0,k=64):
        C=V(c);X=V((cos(yaw),sin(yaw),0));Z=V((0,0,1))
        X,Z=cos(tilt)*X+sin(tilt)*Z,cos(tilt)*Z-sin(tilt)*X
        N=X.cross(Z);rings=[]
        for j in range(k):
            a=tau*j/k
            r=(tall*cos(a)*X+wide*sin(a)*Z).normalized()
            q=C+wide*cos(a)*X+tall*sin(a)*Z+twist*(cos(20*a)*r+sin(20*a)*N)
            w=wire*(1+(.116*cos(flute*a) if flute else 0))
            rings.append([vert(q+w*(cos(t)*r+sin(t)*N),dye*(.86+.11*sin(t)+.03*cos(17*a))) for t in np.arange(10)*tau/10])
        shell(rings,brass,True)
    def bead(c,r,dye,stone=False):
        C=V(c);rings=[]
        for j in range(23 if stone else 12):
            a=pi*(.001+.998*j/(22 if stone else 11))
            line=[]
            for t in np.arange(42 if stone else 18)*tau/(42 if stone else 18):
                f=sin(a)*(1-.084*cos(a) if stone else 1)
                color=dye*(.76+.14*cos(a)+.08*sin(7*t+14*a)*sin(3*t-5*a)) if stone else dye
                q=C+V((r[0]*cos(t)*f,r[1]*sin(t)*f,r[2]*cos(a)))
                line.append(vert(q,color))
            rings.append(line)
        shell(rings,glass if stone else brass,False)
    bead((7.263,-1.743,160.017),(.081,.081,.192),gold)
    bead((7.256,-1.739,160.088),(.104,.101,.094),edge)
    bead((7.263,-1.732,159.308),(.069,.078,.262),gold)
    bead((7.263,-1.703,159.104),(.145,.162,.119),edge)
    bead((7.263,-1.65,158.985),(.23,.239,.122),gold)
    hoop((7.263,-1.654,158.964),.244,.244,.028,edge,0,0,k=48)
    faces=list(b.faces)[nf:]
    bmesh.ops.recalc_face_normals(b,faces=faces)
    stats=dict(vertices=len(b.verts)-start,triangles=len(faces),seated=len(inside),center=center.tolist())
    b.normal_update();b.to_mesh(m);b.free();m.update()
    return stats
