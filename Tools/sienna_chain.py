"""Arc-length spaced interlocked safety chain for Marl."""
from patina_metal import Forge,read,install,V,tau,pi,sin,cos,np,BRASS,HIGH
def chain(self,anchors):
    # Two studs on the swept tab are linked by a short safety chain.
    # The path follows the convex collar and drops under its own weight.
    (p,n,r),(q,w,s)=anchors
    v=(q-p).normalized()
    def anchor(center,normal,radius,direction):
        radial=(direction-direction.dot(normal)*normal).normalized()
        root=center+radial*radius*1.013+normal*.315
        eye=[root+.141*(radial*cos(tau*j/32)+normal*sin(tau*j/32)) for j in range(32)]
        self.wire(eye,normal.cross(radial),.037,BRASS,10)
        return center+radial*radius*1.31+normal*.342
    first=anchor(p,n,r,v)
    last=anchor(q,w,s,-v)
    def at(t):
        radial=n.lerp(w,t).normalized()
        return first.lerp(last,t)+(radial*.261+V((0,0,-.332)))*4*t*(1-t)
    count=11
    arcs=[at(i/80) for i in range(81)]
    d=np.cumsum([.0]+[(b-a).length for a,b in zip(arcs,arcs[1:])])
    step=d[-1]/(count-1)
    # Alternating planes let the two narrow link ends actually interlock.
    for i in range(count):
        t=np.interp(i*step,d,np.arange(81)/80.)
        p=at(t)
        axis=(at(t+.012)-at(t-.012)).normalized()
        tangent=n.lerp(w,t).cross(axis).normalized()
        angle=(i%2)*pi*.5+.037*sin(i*2.14)
        across=tangent*cos(angle)+axis.cross(tangent)*sin(angle)
        up=axis.cross(across)
        path=[p+axis*(step*.698*cos(j*tau/24))+across*(.118*sin(j*tau/24)) for j in range(24)]
        self.wire(path,up,.029,BRASS if i%2 else HIGH,8)


def check(mesh,stats):
    from mathutils.bvhtree import BVHTree
    m=len(mesh.polygons)
    chain_start=m-11*384
    anchors_start=chain_start-2*640
    def tree(a,b):
        vertices=[v.co[:] for v in mesh.vertices]
        polys=[p.vertices[:] for p in mesh.polygons[a:b]]
        return BVHTree.FromPolygons(vertices,polys,all_triangles=True)
    chain=[tree(chain_start+i*384,chain_start+(i+1)*384) for i in range(11)]
    anchors=[tree(anchors_start+i*640,anchors_start+(i+1)*640) for i in range(2)]
    leather=tree(0,m-stats['new_triangles'])
    studs=tree(m-stats['new_triangles'],anchors_start)
    for i,T in enumerate(chain):
        for other in [leather,studs,*anchors,*chain[i+1:]]:
            assert not T.overlap(other),('chain overlap',i)
    stats['link_contact_check']='clear'

