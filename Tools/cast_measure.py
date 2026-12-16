"""Centimetre measurements on the actual front surfaces of Torrid characters."""
from pathlib import Path
import numpy as np,struct,sys,json
R=Path(__file__).resolve().parents[1]
D=R/'Art/Cast'
def models(n):
    path=D/'Inputs'/n
    return path if (path/(n+'.tide')).exists() else R/'Content/Models'
def plates(n):
    return models(n) if models(n)!=R/'Content/Models' else R/'Art/Figures'
def load(n):
    path=models(n)
    with (path/(n+'.tide')).open('rb') as f:
        tag,v,i,h=struct.unpack('<4siif',f.read(16))
        assert tag==b'FIG1'
        a=np.fromfile(f,'<f4',8*v).reshape(v,8)
        tri=np.fromfile(f,'<i4',i).reshape(-1,3)
    face=np.fromfile(path/(n+'.face'),'<f4').reshape(v,3)
    with (path/(n+'.rig')).open('rb') as f:
        tag,total,first,count=struct.unpack('<4siii',f.read(16))
        assert tag==b'RIG1' and total==v and count==32
        piv=np.fromfile(f,'<f4',96).reshape(32,3)[:,[1,0,2]]
        digits=np.fromfile(f,'<f4').reshape(-1,3)
    assert first+len(digits)==v and np.isfinite(a).all() and tri.max()<v
    return a[:,[1,0,2,4,3,5,6,7]],tri,h,face,first,piv,digits
if __name__=='__main__':
    from works_finish import raster,cv
    for name in sys.argv[1:] or json.loads((D/'Roles.json').read_text(encoding='utf-8-sig')):
        a,tri,h,face,first,piv,digits=load(name)
        x,y,z=a[:,:3].T
        q=np.column_stack((x*20+300,(h-z)*20,-y))
        dep,fields=raster(q,tri,np.column_stack((a[:,3:],face)),600)
        lit=np.clip((fields[:,:,:3]@np.array([-.4,-.68,.42]))*.58+.39,0,1)*255
        gray=cv.cvtColor(lit.astype('uint8'),cv.COLOR_GRAY2BGR)
        def read(s):return cv.imread(str(plates(name)/(name+s+'.png')))
        col=cv.remap(read('Color'),fields[:,:,3:5]*np.array(read('Color').shape[1::-1],'f'), None,cv.INTER_LINEAR)
        ref=cv.remap(read(''),(fields[:,:,5:7]*np.array(read('').shape[1::-1],'f')),None,cv.INTER_LINEAR) if face[:,2].any() else col
        fg=fields[:,:,7:8]
        img=(col*(1-fg)+ref*fg).astype('uint8')
        img[dep<-9999]=0
        for im in (gray,img):
            im[::50]=im[::50]//2+[55,45,0]; im[:,::50]=im[:,::50]//2+[55,45,0]
        cv.imwrite(str(D/(name+'Fit.png')),np.hstack((gray,img)))
        np.save(D/(name+'Depth.npy'),dep)
        print(name,first,h,piv[::16],flush=True)
