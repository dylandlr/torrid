"""Lid contact adjustment for the two Studio heads. Rest space in cm."""
import numpy as np
from kohl_validate import read
from ochre_lids import topology

def fit(face,rig,ed):
    assert face.parent==rig and ed in ('Marl','Brine')
    m=face.data
    ks=m.shape_keys.key_blocks
    assert len(ks)==39 and m.has_custom_normals
    folds,wet,lashes=topology(m)
    p=read(ks[0].data,'co')
    assert len(folds)==2 and len(wet)==4
    count=0
    stats={}
    for group in folds:
        ring=group.reshape(15,96)
        side=1 if p[group[0],0]>0 else -1
        name='LidR' if side>0 else 'LidL'
        q=read(ks[name].data,'co')
        # The two inner bevels pass one another at the end of the blink.
        # Relieve pressure where lashes emerge, while keeping the inner lip sealed.
        j=np.arange(96);upper=j<48
        gap=q[ring[0,(-j)%96],2]-q[ring[0],2]
        depth=np.maximum(0.,np.abs(gap)-.009)
        taper=np.array([.71,1.,1.,1.,.941,.821,.675,.508,.360,.221,.129,.062,.016,0.,0.])
        dz=.875*depth*np.where(upper,.54,-.46)
        dz[gap*(1.-2.*upper)>0]=0.
        shift=np.zeros_like(q)
        shift[ring,2]=taper[:,None]*dz
        # Follow the lower meniscus on its original half-segment grid.
        for g in wet:
            if side*p[g[0],0]<=0:continue
            if len(g)==522:
                shift[g.reshape(87,6),2]=taper[0]*np.interp(np.linspace(51.,94.,87),j,dz)[:,None]
            else:
                t=np.linspace(0.,1.,21);w=.61+.13*t
                k=.3+8.8*t
                delta=w*np.interp(48+k,j,dz)+(1-w)*np.interp(48-k,j,dz)
                shift[g.reshape(21,10),2]=taper[0]*delta[:,None]
        guides=ring[1:4]
        a=guides.flatten();b=np.roll(guides,-1,axis=1).flatten()
        vec=p[b]-p[a];inv=1./np.maximum(1e-10,(vec*vec).sum(1))
        for g in lashes:
            if side*p[g[0],0]<=0:continue
            # Bind each follicle at its original parametric coordinate.
            v=p[g[:3]].mean(0)-[0,.010,0]-p[a]
            t=np.clip((vec*v).sum(1)*inv,0.,1.)
            err=np.linalg.norm(v-t[:,None]*vec,axis=1)
            k=err.argmin()
            assert err[k]<.00015
            shift[g]=shift[a[k]]*(1.-t[k])+shift[b[k]]*t[k]
            if k%96<48:
                # Roll upper tips forward in small groups around their roots.
                # Preserve shaft length and width, and leave the foot fixed.
                u=k%96+t[k]
                angle=np.radians(-10.-2.8*np.sin(2.11*u+side))
                c,s=np.cos(angle),np.sin(angle)
                h=g.reshape(5,3)
                line=q[h].mean(1)
                y,z=(line-line[0])[:,1:].T
                shift[h,1]+=((c-1.)*y-s*z)[:,None]
                shift[h,2]+=((c-1.)*z+s*y)[:,None]
            count+=1
        assert np.isfinite(shift).all()
        ids=np.flatnonzero((shift!=0.).any(1))
        q[ids]+=shift[ids]
        ks[name].data.foreach_set('co',q.ravel())
        stats[name]={'vertices':len(ids),'max_mm':round(float(10*np.linalg.norm(shift,axis=1).max()),4),
                     'center_overlap_mm':round(float(10*(q[ring[0,72],2]-q[ring[0,24],2])),4)}
    m.update()
    assert count==len(lashes)
    return dict(lashes=count,**stats)

