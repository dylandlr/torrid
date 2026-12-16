"""Umber. Reshape canthi, upper margin, brows and lash fans on Flax, in cm."""
import numpy as np
from kohl_validate import components,read
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3-2*t)
def install(face,rig,ed):
    m=face.data;k=m.shape_keys.key_blocks
    p=read(k[0].data,'co')
    t=read(m.polygons,'vertices',3,'i')
    mat=read(m.polygons,'material_index',1,'i').ravel()
    def groups(slot):return list(components(t[mat==m.materials.find(slot)]))
    b=ed=='Brine'
    x0,z0,w=(2.908,165.53,1.246) if b else (3.156,165.25,1.365)
    delta=np.zeros_like(p);curl=np.zeros_like(p);right=np.zeros(len(p),bool)
    data=m.color_attributes['Base'].data;colors=read(data,'color',4)
    # The opening at the nose slopes down to meet a small duct.
    # Outer third rolls up. No differential displacement on closing.
    def shift(q):
        u=np.clip((abs(q[:,0])-x0)/w,-1,1)
        return ((.053 if b else .11)*u+(-.008 if b else -.049)+(.035 if b else .061)*np.maximum(u,0.)**3)
    folds=groups('Fold')
    assert len(folds)==2
    for g in folds:
        i=g.reshape(15,96)
        assert np.all(np.diff(g)==1)
        d=shift(p[i[0]])
        # Leave the skin seam and UV registration untouched. Carry
        # the complete lash attachment zone before rolling off the edit.
        taper=np.array([1,1,1,1,1,.95,.8,.64,.45,.29,.14,.055,.014,0,0])
        delta[i,2]=taper[:,None]*d[None,:]
        # Round the fold into the upper orbit. Add a narrow shadow at the crease.
        phi=np.arange(96)*np.pi/48
        arch=np.maximum(0,np.sin(phi))
        delta[i[5:11],1]+=np.array([-.011,-.022,.012,.042,.021,.006])[:,None]*arch
    for g in groups('Meniscus'):
        delta[g,2]=shift(p[g])
    lashes=groups('Lash')
    rng=np.random.default_rng(41628)
    guides=np.concatenate([g.reshape(15,96)[1:4] for g in folds],axis=0)
    left=guides.ravel()
    c=np.roll(guides,-1,axis=1).ravel()
    chord=p[c]-p[left]
    inv=1./np.maximum(1.e-12,np.sum(chord**2,axis=1))
    for g in lashes:
        j=g.reshape(5,3)
        anchor=p[j[0]].mean(0)
        u=np.clip((abs(anchor[0])-x0)/w,-1.,1.)
        tooth=1 if anchor[0]>0 else -1
        upper=p[j[-1],2].mean()>anchor[2]-.01
        # Roots and first section follow the same fold transform. Change only
        # distal curvature. Withdraw the tips through a full blink.
        # Recover the exact interpolated attachment within the source row.
        # Use this transform for the entire shaft even at the outer canthus.
        home=anchor-np.array([0,.012,0])
        d=home-p[left]
        f=np.clip((d*chord).sum(axis=1)*inv,0.,1.)
        err=np.linalg.norm(d-f[:,None]*chord,axis=1)
        n=err.argmin()
        assert err[n]<.00021,err[n]
        delta[g]=(1-f[n])*delta[left[n]]+f[n]*delta[c[n]]
        # Seat the first triangle 0.10 mm behind the reshaped margin.
        delta[j[0],1]-=.002
        v=np.array([0,0,.16,.55,1.])[:,None]
        if upper:
            a=(.5+.5*u)**1.32
            curl[j,0]=v*tooth*(rng.uniform(-.032,.025)+(.06 if b else .145)*a)
            curl[j,2]=v*(rng.uniform(.014,.055)+(.023 if b else .055)*a)
            curl[j,1]=v*(.022-.06*a)
        else:
            curl[j,2]=v*rng.uniform(.006,.035)
        # Slightly lighter, finer tips on closing, preserving the root triangle.
        center=p[j].mean(1,keepdims=True)
        delta[j]+=(p[j]-center)*(-.17*v[:,:,None])
        colors[j,:3]*=(1.+.41*v[:,:,None])
        right[g]=tooth>0
    brow=groups('Brow')
    strips=[g for g in brow if len(g)==10]
    bases=[g for g in brow if len(g)>10]
    assert len(strips)==(1325 if b else 2145)
    # Align the root with the orbital plane. Break up the inner and outer
    # margins using raised, individual tapered hairs over recessed backing.
    for g in brow:
        a=abs(p[g,0]);sg=np.sign(p[g,0])
        inner=smooth((2.51-a)/1.31);end=smooth((a-4.39)/1.49)
        delta[g,2]+=(-.072 if b else -.219)*inner+(.06 if b else .079)*end
        delta[g,0]-=sg*(.048 if b else .153)*end
        if len(g)>10:
            delta[g,1]+=.119*inner+.109*end
            colors[g,:3]+=inner[:,None]*np.array([.059,.028,.019])
        else:
            v=np.linspace(0.,1.,5).repeat(2)
            delta[g,2]+=v*(rng.uniform(-.012,.025)+inner*rng.uniform(-.026,.156))
            delta[g,0]+=v*inner*sg*rng.uniform(-.074,.063)
            # Make the random direction consistent for both sides of each ribbon.
            delta[g,1]+=inner*rng.uniform(-.017,.053)
            if b:colors[g,:3]*=rng.uniform(1.06,1.83)
    q=read(k[0].data,'co')
    for key in k:
        key.data.foreach_get('co',q.ravel())
        q+=delta
        if key.name=='LidL':q[right]+=curl[right]
        elif key.name=='LidR':q[~right]+=curl[~right]
        else:q+=curl
        key.data.foreach_set('co',q.ravel())
    m.vertices.foreach_set('co',(p+delta+curl).ravel())
    data.foreach_set('color',np.clip(colors,0.,1.).ravel());m.update()
    return dict(rings=len(folds),lashes=len(lashes),brows=len(strips),carriers=len(bases),max_offset_mm=float(np.linalg.norm(delta+curl,axis=1).max()*10))

