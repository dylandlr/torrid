"""Fit guide directions to the waves on the actual worn head, in scalp coordinates.

Compute the structure tensor from both sculpted relief and the barbered
pigment. Follow it as an unoriented line field. The part and the crown
provide direction only. This avoids combing across the sculpted ridges.
"""
import numpy as np
from scipy import ndimage
from oak_scalp import A,B,STEP,sample,unit

def field(r, rgb):
    parts=[]
    for data, sigma, weight in [(r,1.07,.56),(rgb[:,:,:3].mean(-1),.56,.44)]:
        hp=ndimage.gaussian_filter(data,sigma*STEP)-ndimage.gaussian_filter(data,4.3*STEP)
        x,y=np.gradient(hp)
        def window(m):
            return ndimage.gaussian_filter(m,2.05*STEP)
        xx,xy,yy=window(x*x),window(x*y),window(y*y)
        # Double angle removes sign ambiguity. Limit contributions from
        # nearly flat patches. The vector magnitude is a confidence estimate.
        energy=xx+yy
        parts.append(np.stack((xx-yy,-2*xy),-1)*(weight/(energy+np.median(energy)*.12+1.e-12))[...,None])
    return np.sum(parts,axis=0)


def trace(flow,a,b,da,db,bow,ts):
    x=a.copy()
    y=b.copy()
    theta=np.tanh((a+16.)*.42)
    fan=np.exp(-((b-47.)/15.)**2)*np.exp(-(abs(a)/41.)**8)
    da=da+theta*fan*db*.71
    length=np.hypot(da,db)
    step=length/(ts.shape[1]-1)
    last=unit(np.concatenate((da,db),axis=1))
    coords=[(x,y)]
    for t in ts[0,1:]:
        dx=da+bow*np.pi*np.cos(np.pi*t)
        prior=unit(np.concatenate((dx,db),axis=1))
        measured=np.concatenate([sample(flow[:,:,j],x,y) for j in range(2)],axis=1)
        half=.5*np.arctan2(measured[:,1],measured[:,0])
        axis=np.column_stack((np.sin(half),np.cos(half)))
        target=unit(prior*.6+last*.4)
        dot=(axis*target).sum(1,keepdims=True)
        axis=np.where(dot<0,-axis,axis)
        trust=np.clip(np.linalg.norm(measured,axis=1,keepdims=True)*1.32,0,.94)*np.clip(abs(dot)*2.6,.1,1.)
        direction=unit((1.-trust)*target+trust*axis)
        last=unit(last*.35+direction*.65)
        x=x+last[:,:1]*step
        y=y+last[:,1:]*step
        coords.append((x,y))
    return (np.concatenate(part,axis=1) for part in zip(*coords))
