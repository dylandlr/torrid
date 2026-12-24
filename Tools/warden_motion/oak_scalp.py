"""Fit a two-angle scalp chart directly on the worn Oakum mesh (cm).

The frontal quiff folds over in both top and front projection. Rays start
inside the skull and follow the locks over the crown. Preserve the outer
hit at folds. Only the scalp is fitted. No head, neck or eye edits.
"""
import hashlib
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from pathlib import Path
from PIL import Image

PROJECT = Path(__file__).resolve().parents[2]
ROOT = PROJECT / 'Saved/WardenDetail/Oakum'
SIGNATURE = '454f707078de77674cb32d83c9eb72593f871a0321fccd87e956d77932268e60'
CENTER = np.array([0., 0., 164.3])
STEP = 3
A = np.arange(-86*STEP,86*STEP+1)/STEP
B = np.arange(-7*STEP,200*STEP+1)/STEP


def direction(a, b):
    t, u = np.deg2rad(a), np.deg2rad(b)
    return np.stack((np.sin(t), -np.cos(t)*np.cos(u), np.cos(t)*np.sin(u)), -1)


def unit(vec):
    return vec / np.maximum(1e-10, np.linalg.norm(vec, axis=-1, keepdims=True))


def angles(p):
    x, y, z = np.moveaxis(unit(p-CENTER), -1, 0)
    return np.rad2deg(np.arcsin(x)), np.rad2deg(np.arctan2(z,-y))


def sample(img, a, b, order=1):
    return ndi.map_coordinates(img, ((a-A[0])*STEP, (b-B[0])*STEP), order=order, mode='nearest')


def fit():
    data = np.load(ROOT/'Oakum.npz')
    v = data['p']
    assert hashlib.sha256(v.tobytes()).hexdigest() == SIGNATURE
    tri, uv = data['tri'], data['uv']
    ok = (v[tri,2].max(1)>157)
    t, uv = v[tri[ok]].astype(float) - CENTER, uv[ok]
    acc = cKDTree(unit(t.mean(1)))
    rays = direction(*np.meshgrid(A, B, indexing='ij')).reshape(-1,3)
    out = np.empty((len(rays),3), 'f')
    dot = lambda x,y: np.einsum('...i,...i->...',x,y)
    e1, e2 = t[:,1]-t[:,0], t[:,2]-t[:,0]
    n = np.cross(e1,e2)
    d = dot(n,t[:,0])
    eU = np.cross(t[:,0],e2)
    eV = np.cross(e1,t[:,0])
    for base in range(0,len(rays),8192):
        ray = rays[base:base+8192,None,:]
        ix = acc.query(ray[:,0], k=18)[1]
        denom = dot(ray,n[ix])+1e-20
        u,v = -dot(ray,eU[ix])/denom,-dot(ray,eV[ix])/denom
        keep = (u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)
        r = np.where(keep,d[ix]/denom,-1.)
        i=np.arange(len(ray))
        best = r.argmax(1)
        bu,bv = u[i,best,None],v[i,best,None]
        sample_uv=uv[ix[i,best]]
        out[base:base+len(ray),0] = r[i,best]
        out[base:base+len(ray),1:] = np.sum(sample_uv*np.stack((1-bu-bv,bu,bv),axis=1),axis=1)
    valid = out[:,0]>4
    assert valid.mean()>.96,valid.mean()
    out = out.reshape(len(A),len(B),3)
    near = ndi.distance_transform_edt(~valid.reshape(len(A),len(B)), return_distances=False, return_indices=True)
    r,u,v = out[tuple(near)].transpose(2,0,1)
    with Image.open(ROOT/'HD_Pigment.png') as im:
        rgb = np.asarray(im)[np.floor((1-v)*im.height).astype(int)%im.height,
                             np.floor(u*im.width).astype(int)%im.width,:3].copy()
    # Avoid turning individual decimation facets into crimped strands.
    smooth = ndi.gaussian_filter(r,.83*STEP)
    np.savez(ROOT/'Dome.npz',radius=r,smooth=smooth,rgb=rgb,hit=valid)
    print('dome',r.shape,round(valid.mean(),6))
    for a in np.arange(-62,63,4):
        stripe = rgb[abs(A-a)<1,:,0]
        loc = (B>max(0,31-abs(a)**1.4/8))&(B<55)
        hits = B[loc&(np.median(stripe,0)<85)]
        print(a,round(hits.min(),1) if len(hits) else '-',end=' / ')
    print()


if __name__ == '__main__':
    fit()
