"""Fit cheek planes and jewelry to the eye-normalized concept. Dimensions in cm."""
import bpy,bmesh,numpy as np,math,random
from mathutils import Vector as V
from math import sin,cos,tau,pi
def fit(face,ed):
    m=face.data
    keys=m.shape_keys.key_blocks
    read=lambda:np.empty((len(m.vertices),3),'f')
    p=read();keys[0].data.foreach_get('co',p.ravel())
    x,y,z=p.T
    man=ed=='Brine'
    def gaussian(a,b,scale):return np.exp(-((a-b)/scale)**2)
    def ramp(x):return np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    # Leave the complete orbital assembly undisturbed. All members of a
    # skin/strand pair move in the same rest-space field for every morph.
    lateral=abs(x)
    front=ramp((-y-1.)/4.65)
    side=ramp((lateral-3.65)/2.2)*ramp((1.8-y)/6.)
    cheek=side*gaussian(z,160.16,2.05)*gaussian(lateral,5.35,2.5)
    corner=side*gaussian(z,163.,1.62)*gaussian(lateral,6.,1.25)
    chin=front*gaussian(z,156.77,2.1)*gaussian(lateral,3.92,2.25)
    mouth=front*gaussian(x,0.,2.25)*gaussian(z,159.,1.13)
    alar=front*gaussian(lateral,1.29,.72)*gaussian(z,161.3,.85)
    ear=ramp((lateral-6.21)/1.54)*ramp((y+3.8)/2.)*gaussian(z,163.,4.5)
    offx=np.sign(x)*((.113 if man else .27)*cheek-(.12 if man else .245)*corner+(.15 if man else .115)*chin
                    -(.06 if man else .084)*alar+(-.385 if man else .04)*ear)
    offy=-(.16 if man else .27)*cheek-.125*chin-.083*mouth
    offz=(z-(159.075 if man else 158.86))*mouth*(.245 if man else .113)+(-.126 if man else .062)*mouth
    offz+=(-.14 if man else .091)*front*gaussian(x,0,1.24)*gaussian(z,161.51,1.11)
    # Both the physical ear pendants and the scanned surfaces share the taper.
    offset=np.column_stack((offx,offy,offz)).astype('f')
    indices=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',indices)
    corners=np.empty((len(m.polygons),3),'i');m.loops.foreach_get('vertex_index',corners.ravel())
    tags=[mat.name for mat in m.materials]
    def ids(name):return np.unique(corners[indices==tags.index(name)].ravel())
    ocular=np.concatenate([ids(name) for name in ('Fold','Iris','Cornea','Sclera','Meniscus','Lash')])
    offset[ocular]=0.
    if man:
        # Preserve dark guard hairs. Lighten individual greys selectively and
        # fan the distal whisker tips away from the central groove.
        vc=m.color_attributes['Base']
        assert vc.domain=='POINT'
        data=np.empty((len(vc.data),4),'f');vc.data.foreach_get('color',data.ravel())
        idw=ids('Whisker')
        assert len(idw)%10==0
        strands=idw.reshape(-1,10)
        rng=np.random.default_rng(164)
        silver=(data[strands[:,-1],0]>.061)
        below=p[strands[:,0],2]<157.93
        extra=(~silver)&below&(rng.random(len(strands))<.17)
        rgb=data[strands][:,:,:3]
        spread=np.array([.52,.52,.78,.78,.97,.97,1.,1.,.73,.73])
        rgb[silver]*=np.where(below[silver,None,None],2.50,1.65)
        rgb[extra]=(rng.uniform(.16,.46,(extra.sum(),1,1))*spread[None,:,None]*np.array([1.,1.,.96]))
        data[strands,:3]=np.clip(rgb,0.,.97)
        vc.data.foreach_set('color',data.ravel())
        tips=strands[below&(silver|extra)]
        offset[tips,1]-=.068*np.linspace(.0,1.,10)[None,:]
    for key in keys:
        q=read();key.data.foreach_get('co',q.ravel())
        key.data.foreach_set('co',(q+offset).ravel())
    m.vertices.foreach_set('co',(p+offset).ravel());m.update()
    assert np.max(abs(offset[ocular]))==0 and np.max(abs(offset))<.52
    return dict(shift_cm=[float(np.abs(v).max()) for v in offset.T],ocular_vertices_fixed=len(ocular),extra_silver=int(extra.sum()) if man else 0)

def decorate(face,rig,ed):
    m=face.data
    def make(name,metal,rough):
        mat=bpy.data.materials.new(name);mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF')
        vc=mat.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='Base'
        vc.location=(-450,245)
        mat.node_tree.links.new(vc.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=rough
        m.materials.append(mat)
        return len(m.materials)-1
    brass=make('Chased',.86,.282)
    glass=make('Faience',.075,.176) if ed=='Marl' else None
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
    if ed=='Brine':
        hoop((7.46,-.43,160.37),.37,.49,.066,gold,1.05,.09)
        bead((7.29,-.87,160.7),(.102,.096,.102),edge)
        hoop((7.5,-.385,159.94),.104,.085,.029,edge,.25,-.43,k=28)
    else:
        # A wire hoop and a fluted sleeve follow the upper and lower piercings.
        hoop((7.353,-1.736,160.98),1.033,.799,.071,gold,-.133,.47)
        hoop((7.353,-1.736,160.98),1.023,.787,.019,edge,-.133,.47,.072,k=176)
        hoop((8.04,-.46,162.013),.763,.596,.111,old,-.57,.127)
        hoop((8.04,-.52,162.071),.769,.605,.064,edge,-.57,.127,flute=26,k=130)
        hoop((8.04,-.52,161.965),.765,.601,.046,gold,-.57,.127)
        bead((7.25,-1.762,159.55),(.125,.135,.14),gold)
        hoop((7.23,-1.724,159.69),.151,.251,.04,edge,.619,-.08,k=42)
        bead((7.265,-1.565,158.35),(.536,.585,.604),V((.026,.56,.546)),True)
        for j in range(3):
            hoop((7.25,-1.85,158.91+j*.059),.256-.041*j,.056,.04,gold,0,0,k=48)
        bead((7.27,-1.56,157.735),(.117,.126,.084),gold)
        bead((7.27,-1.56,157.621),(.074,.077,.095),edge)
    faces=list(b.faces)[nf:]
    bmesh.ops.recalc_face_normals(b,faces=faces)
    stats=dict(vertices=len(b.verts)-start,triangles=len(faces))
    b.normal_update();b.to_mesh(m);b.free();m.update()
    return stats

