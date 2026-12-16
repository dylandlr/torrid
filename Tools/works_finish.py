"""Reproject matched service machine paint from the original plates onto GLB UVs.
Run python -B Tools/works_finish.py [Dew ...]. Needs numpy, scipy, numba and
opencv-python-headless (optionally installed locally in Saved/WorksBakePkgs).
Inputs read-only. Scratch renders go in Saved/WorksBake. No model downloads.
"""
import argparse
from pathlib import Path
import os, json, struct, sys, hashlib
ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'Saved/WorksBake'
WORK.mkdir(exist_ok=True, parents=True)
os.environ['NUMBA_CACHE_DIR'] = str(WORK / 'cache')
sys.path.insert(0, str(ROOT / 'Saved/WorksBakePkgs'))
import cv2 as cv
import numpy as np
from numba import njit
from scipy.optimize import minimize

cv.setNumThreads(4)
cv.ocl.setUseOpenCL(False)
SRC = ROOT / 'Art/Service'
DEST = SRC / 'Finish'
NAMES = ('Dew', 'Sweep', 'Porter', 'Mole')

def glb(path):
    raw = path.read_bytes()
    n = struct.unpack_from('<I', raw, 12)[0]
    meta = json.loads(raw[20:20+n])
    obj, = meta['meshes']
    prim, = obj['primitives']
    def read(idx, width):
        a = meta['accessors'][idx]
        view = meta['bufferViews'][a['bufferView']]
        assert 'byteStride' not in view
        start = n+28 + view.get('byteOffset',0) + a.get('byteOffset',0)
        ty = {5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]
        return np.frombuffer(raw, dtype=ty, count=a['count'] * width,
                             offset=start).reshape(-1,width).copy()
    a = prim['attributes']
    tex = meta['materials'][prim['material']]['pbrMetallicRoughness']['baseColorTexture']['index']
    img = meta['images'][meta['textures'][tex]['source']]
    view = meta['bufferViews'][img['bufferView']]
    start = n+28 + view.get('byteOffset',0)
    base = cv.imdecode(np.frombuffer(raw,dtype='u1',offset=start,count=view['byteLength']),cv.IMREAD_COLOR)
    return (read(a['POSITION'],3),read(a['NORMAL'],3),read(a['TEXCOORD_0'],2),
            read(prim['indices'],1).reshape(-1,3).astype('i4'),base)

@njit(cache=True)
def raster(points, faces, attr, w, uvpass=False):
    # Pixel centres at integer coordinates. Depth increases toward the camera.
    depth = np.full((w,w),-1e7,np.float32)
    out = np.zeros((w,w,attr.shape[1]),np.float32)
    for a,b,c in faces:
        x0,y0,z0 = points[a]
        x1,y1,z1 = points[b]
        x2,y2,z2 = points[c]
        xl = max(0,int(np.ceil(min(x0,x1,x2))))
        xh = min(w-1,int(np.floor(max(x0,x1,x2))))
        yl = max(0,int(np.ceil(min(y0,y1,y2))))
        yh = min(w-1,int(np.floor(max(y0,y1,y2))))
        dx1,dy1 = x1-x0,y1-y0
        dx2,dy2 = x2-x0,y2-y0
        d = dx1*dy2 - dx2*dy1
        if abs(d)<1e-10: continue
        for y in range(yl,yh+1):
            for x in range(xl,xh+1):
                l1 = ((x-x0)*dy2-(y-y0)*dx2)/d
                l2 = ((y-y0)*dx1-(x-x0)*dy1)/d
                l0 = 1-l1-l2
                if min(l0,l1,l2)<-1e-6: continue
                z = z0*l0 + z1*l1 + z2*l2
                if uvpass and depth[y,x]>-1e6:
                    if min(l0,l1,l2)>1e-5: depth[y,x] = -1.
                    continue
                if z<=depth[y,x]: continue
                depth[y,x] = z
                for i in range(attr.shape[1]):
                    out[y,x,i] = l0*attr[a,i]+l1*attr[b,i]+l2*attr[c,i]
    return depth, out

def matrix(yaw,pitch):
    a,p = np.deg2rad([yaw,pitch])
    ca,sa,cp,sp = np.cos(a),np.sin(a),np.cos(p),np.sin(p)
    return np.array([[ca,0,-sa],[sa*sp,-cp,ca*sp],[sa*cp,sp,ca*cp]],'f4')

def project(pos, pose, w):
    yaw,pitch,scale,x,y = pose
    v = (pos @ matrix(yaw,pitch).T)*(w*scale)
    v[:,0] += x*w-.5
    v[:,1] += y*w-.5
    return v.astype('f4',copy=False)

def paint(base, uv):
    coord = uv[:,:,:2]*np.array(base.shape[1::-1],'f4')-.5
    return cv.remap(base, coord, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REPLICATE)

def detect(ref):
    low,high = ref.min(2),ref.max(2)
    return cv.morphologyEx(np.uint8((high-low>17)|(high<127)),cv.MORPH_CLOSE,np.ones((5,5),'u1'))

def align(name, ref, pos, normals, uv, faces, base):
    w = 224
    scaled = cv.resize(ref,(w,w),interpolation=cv.INTER_AREA)
    valid = detect(scaled)
    x,y,b,h = cv.boundingRect(valid)
    target = np.float32(scaled)
    attr = np.ascontiguousarray(uv)
    def initial(a,p):
        points = pos @ matrix(a,p).T
        lo,hi = points[:,:2].min(0),points[:,:2].max(0)
        scale = max(b,h)/w/max(hi-lo)
        tx,ty = np.array((x+b/2,y+h/2))/w - (lo+hi)*scale/2
        return [a,p,scale,tx,ty]
    def score(pose,show=False):
        dep, buf = raster(project(pos,pose,w),faces,attr,w)
        fg = dep>-1e6
        im = paint(base,buf)
        visible = fg & (valid>0)
        if show:
            im[~fg] = 206
            return im
        err = np.mean(np.abs(target-im),axis=2).clip(0,90)
        return (np.count_nonzero(fg!=(valid>0))*115+np.sum(err*visible))/max(1,np.count_nonzero(valid))
    seeds = [initial(a,p) for a in range(-180,180,15) for p in [0,12,24]]
    best = min(seeds,key=score)
    print(name,'seed',list(map(float,best)),float(score(best)),flush=True)
    pose = minimize(score,best,method='Powell',options={'maxiter':6,'ftol':0.0006}).x
    print(name,'fit',pose,float(score(pose)),flush=True)
    cv.imwrite(str(WORK/(name+'_pose.jpg')),np.hstack((scaled,valid[...,None]*np.full_like(scaled,255),score(best,True),score(pose,True))))
    (WORK/(name+'_pose.json')).write_text(json.dumps(pose.tolist()))
    return pose

def byte(im):
    return np.clip(np.rint(im),0,255).astype('u1')

def blur(im,s):
    if s <= 5:
        return cv.GaussianBlur(im,(0,0),s)
    h,w = im.shape[:2]
    down = max(2,int(s/3))
    small = cv.resize(im,(w//down,h//down),interpolation=cv.INTER_AREA)
    return cv.resize(cv.GaussianBlur(small,(0,0),s/down),(w,h),interpolation=cv.INTER_LINEAR)

def positive(t):
    return np.clip(t,0.,1.)

def shade(dep, nz, im):
    # Temporary soft light for image registration and proof lighting only.
    lit = .52+.5*positive(nz)
    fg = np.float32(dep>-1e5)
    for r in [3.,10.,30.]:
        k = dep.shape[0]/640*r
        diff = blur(dep*fg,k)/np.maximum(blur(fg,k),1e-5)-dep
        lit *= 1.-.34*positive(diff/(k*1.1))
    out = byte(im*lit[...,None])
    out[fg==0] = 207
    return out

def view(pos, norms, uv, faces, base, pose, w):
    verts = project(pos,pose,w)
    attr = np.column_stack((uv, norms @ matrix(*pose[:2])[2]))
    dep, buf = raster(verts,faces,attr,w)
    return dep, buf[:,:,:2],buf[:,:,2],paint(base,buf)

def calibrate(name,ref,pose,pos,norms,uv,faces,base):
    w = 640
    dep,coords,nz,im = view(pos,norms,uv,faces,base,pose,w)
    comp = [cv.resize(ref,(w,w),interpolation=cv.INTER_AREA),shade(dep,nz,im)]
    if name=='Dew':
        for a in [46,65]:
            d,_,n,im2 = view(pos,norms,uv,faces,base,[a,8,*pose[2:]],w)
            comp.append(shade(d,n,im2))
    for i,p in enumerate(comp):
        for k in range(0,w,80):
            p[:,k] = p[:,k]//2+[76,72,0]
            p[k,:] = p[k,:]//2+[76,72,0]
    cv.imwrite(str(WORK/(name+'_reg.jpg')),np.vstack([np.hstack(comp[k:k+2]) for k in range(0,len(comp),2)]))

# Correspondences are in 640-square preview pixels (mesh x,y -> artwork x,y).
# Camera + landmark pairs define one solve. Never apply to a different mesh.
# Dew's head uses a second view because the source turns the beak 46 degrees.
POSE = {
 'Dew':[6.009,8.053,.468802,.489784,.507156],
 'Head':[46.,8.,.468802,.489784,.507156],
 'Sweep':[32.814,5.717,.395603,.485637,.519807],
 'Porter':[1.565,7.823,.470846,.501357,.484163],
 'Mole':[-.163,.828,.411941,.499340,.528726]
}
LANDMARKS = {
 'Head': [
 (199,179,197,172),(236,140,230,133),(265,95,259,88),(271,77,262,75),
 (299,89,297,78),(312,44,302,40),(348,42,331,40),(350,69,332,64),
 (348,85,331,80),(306,109,304,101),(393,79,359,81),(404,101,371,105),
 (383,103,351,104),(376,147,352,148),(345,133,326,137),(336,177,331,178),
 (314,158,304,160),(297,214,294,210),(315,228,324,226)],
 'Dew': [
 (312,183,313,181),(311,212,308,212),(311,235,308,229),(312,275,311,273),
 (316,292,316,292),(315,341,319,342),(358,230,360,233),(250,233,248,237),
 (216,293,206,301),(214,360,199,374),(233,390,229,396),(253,530,250,536),
 (255,317,256,314),(395,235,391,236),(425,309,435,303),(430,362,440,374),
 (408,392,410,396),(388,530,390,536),(382,316,385,315),
 (255,360,261,366),(315,384,319,385),(374,360,374,366),(270,475,271,471),
 (368,475,368,471),(316,449,320,452),(315,490,320,490),(315,515,320,514),
 (278,524,279,521),(359,524,360,521),(319,562,319,564),(231,589,227,588),
 (408,589,413,588),(319,609,320,610)],
 'Sweep':[
 (77,481,82,473),(286,496,271,502),(319,405,321,404),(124,386,131,383),
 (98,361,105,355),(124,315,130,310),(151,312,148,313),(155,341,154,341),
 (155,373,153,374),(189,339,182,340),(232,345,226,343),(240,319,235,316),
 (272,346,269,346),(305,343,304,342),(272,380,270,381),(329,360,320,361),
 (250,394,235,393),(211,396,203,392),(265,422,257,420),(348,420,337,421),
 (359,389,350,386),(369,325,371,321),(377,337,376,337),(411,387,409,386),
 (391,434,383,434),(449,383,456,385),(384,472,375,462),
 (150,263,160,256),(197,236,202,235),(236,211,238,212),(250,227,252,225),
 (265,220,263,210),(307,219,311,220),(380,269,378,267),(394,307,394,301),
 (307,183,319,178),(395,196,393,187),(463,256,458,253),
 (486,370,479,366),(504,370,504,360),(534,380,535,364),(514,410,512,390),
 (208,291,200,289),(231,292,228,293),(242,230,246,228),(272,232,270,231)],
 'Porter':[
 (318,35,320,34),(318,69,320,69),(242,66,246,75),(397,66,393,75),
 (266,96,263,105),(375,96,377,105),(320,110,320,110),(290,134,291,134),
 (349,134,348,134),(318,156,320,157),(319,182,320,182),(318,215,320,207),
 (238,207,235,204),(402,207,405,204),(274,239,272,232),(358,241,367,233),
 (282,266,280,258),(283,310,280,305),(319,265,320,260),(350,288,349,282),
 (275,332,273,330),(364,332,367,330),(318,370,320,368),(318,445,320,440),
 (318,510,320,509),(260,259,256,251),(375,257,383,251),(260,540,262,541),
 (374,540,377,541),(320,557,320,563),(197,571,203,573),(445,571,437,573),
 (320,586,320,593),(320,606,320,614),
 (133,207,119,219),(217,207,225,219),(133,261,120,263),(173,268,166,268),
 (222,261,222,263),(171,303,165,304),(133,390,126,384),(214,390,212,384),
 (424,207,414,219),(509,207,521,219),(423,261,418,263),(467,268,474,268),
 (511,261,521,263),(465,303,474,304),(424,390,426,384),(505,390,514,384)],
 'Mole':[
 (320,158,320,157),(267,163,264,165),(376,163,376,165),(319,188,320,184),
 (319,236,320,233),(320,292,320,293),(252,210,252,207),(387,210,388,207),
 (185,206,181,206),(451,206,459,206),(229,191,231,188),(412,191,409,188),
 (131,249,121,252),(511,249,519,252),(145,277,143,278),(496,277,497,278),
 (198,258,195,256),(441,258,445,256),(200,325,189,325),(439,325,451,325),
 (235,299,238,300),(404,299,402,300),(319,309,320,308),(320,387,320,389),
 (241,385,240,389),(399,385,400,389),(318,460,320,465),
 (77,306,84,303),(563,306,556,303),(78,380,75,370),(562,380,565,370),
 (155,376,149,375),(485,376,491,375),(112,453,117,446),(529,453,523,446),
 (202,451,195,443),(439,451,445,443),(320,510,320,492),(93,495,84,490),
 (190,495,182,490),(448,495,458,490),(543,495,556,490),(148,525,133,515),
 (493,525,505,515)]
}

def warp_field(name,w):
    from scipy.interpolate import RBFInterpolator
    pairs = np.array(LANDMARKS[name],np.float64)
    coarse = 160
    grid = (np.indices((coarse,coarse),np.float64)[::-1].reshape(2,-1).T+.5)*(640/coarse)-.5
    solve = RBFInterpolator(pairs[:,:2], pairs[:,2:]-pairs[:,:2], smoothing=24.)
    return cv.resize(np.float32(solve(grid).reshape(coarse,coarse,2)),(w,w),
                     interpolation=cv.INTER_CUBIC)*(w/640.)

def grid(w):
    yy,xx = np.indices((w,w),np.float32)
    return cv.merge([xx,yy])

def lookup(im,xy):
    return cv.remap(im,xy,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)

def register(name,ref,model):
    # Fit small residuals left by the manually pinned thin-plate spline.
    w = len(model)
    t = 1024
    xy = grid(w)+warp_field(name,w)
    def features(im):
        grey = cv.cvtColor(cv.resize(im,(t,t),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
        return cv.createCLAHE(1.8,(16,16)).apply(blur(grey,1.))
    a,b = features(model),features(lookup(ref,xy))
    dis = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setFinestScale(1)
    flow = blur(dis.calc(a,b,None),4.)
    rev = blur(dis.calc(b,a,None),4.)
    residual = np.linalg.norm(flow+lookup(rev,grid(t)+flow),axis=2)
    mag = np.linalg.norm(flow,axis=2)
    # No dense warp where the inferred motion is large or inconsistent.
    gate = positive((9.-mag)/5.) * positive((6.-residual)/4.)
    flow = blur(flow*gate[...,None],3.)
    xy = lookup(xy,grid(w)+cv.resize(flow,(w,w))*(w/t))
    return xy,cv.resize(gate,(w,w))

def transfer(name,ref,dep,nz,base):
    w = len(ref)
    model = shade(dep,nz,base)
    xy,gate = register(name,ref,model)
    target = lookup(ref,xy)
    # Guard silhouettes in both images. Ignore severe local compression or folds.
    fg = cv.morphologyEx(detect(ref),cv.MORPH_CLOSE,np.ones((17,17),'u1'))
    inset = positive((lookup(cv.distanceTransform(fg,cv.DIST_L2,3),xy)-3.)/8.)
    dx = cv.Sobel(xy,cv.CV_32F,1,0,scale=.125)
    dy = cv.Sobel(xy,cv.CV_32F,0,1,scale=.125)
    area = dx[:,:,0]*dy[:,:,1]-dx[:,:,1]*dy[:,:,0]
    cond = positive((area-.4)*4.)*positive((1.9-area)*2.)
    dz = cv.dilate(dep,None)-cv.erode(dep,None)
    weight = positive((nz-.12)/.42)*positive((21.-dz)/13.)*inset*cond
    # Keep dark recesses and bright light sources from imprinting on the albedo.
    raw = np.float32(target) - np.float32(base)
    broad = blur(raw,22.)
    medium = blur(raw,4.)
    fine = raw-medium
    local = medium-broad
    delta = np.clip(fine,-65.,60.)*.90 + np.clip(local,-46.,41.)*.68
    delta += np.clip(broad,-53.,47.)*.42
    # Cross-material mismatches get just the small paint flecks.
    gap = np.abs(broad).mean(2)
    weight *= (.58+.42*gate)*(.32+.68*positive((119.-gap)/62.))
    weight *= positive((158.-np.abs(raw).mean(2))/60.)
    if name == 'Sweep':
        # The amber glass reflects square studio softboxes. Recover tint from
        # the median of each lens and let the engine handle moving reflections.
        s = w / 640.
        for cx,cy,rx,ry in [(155,341,16,25),(272,346,26,25)]:
            x0,x1 = int((cx-rx-6)*s),int((cx+rx+6)*s)
            y0,y1 = int((cy-ry-6)*s),int((cy+ry+6)*s)
            rect = np.s_[y0:y1,x0:x1]
            yy,xx = np.mgrid[y0:y1,x0:x1].astype('f4')/s
            rad = np.hypot((xx-cx)/rx,(yy-cy)/ry)
            mask = positive((1.12-rad)*5.)
            core = rad < .78
            hue = np.float32(np.median(raw[rect][core],axis=0))
            glass = np.clip(hue*.77,-38.,68.)+np.clip(fine[rect],-12.,9.)*.35
            delta[rect] += mask[...,None]*(glass-delta[rect])
            weight[rect] += mask*(positive((nz[rect]-.1)/.3)-weight[rect])
    if name in ('Dew','Head'):
        # Feather over the solid link between the two neck rings.
        h = np.arange(w,dtype='f4')[:,None]/w*640.
        blend = positive((h-183.)/24.)
        weight *= blend if name=='Dew' else 1.-blend
    weight = np.minimum(blur(weight,1.6),weight*2.)
    delta = np.clip(delta,-73.,67.)*weight[...,None]
    preview = shade(dep,nz,byte(np.float32(base)+delta))
    target[dep<-1.e6] = 207
    def small(im):
        return cv.resize(im,(650,650),interpolation=cv.INTER_AREA)
    cv.imwrite(str(WORK/(name+'_check.jpg')),np.hstack([small(im) for im in
               [model,target,preview]]),[cv.IMWRITE_JPEG_QUALITY,97])
    return delta,weight

@njit(cache=True)
def stamp(owners,proj,dep,delta,weights,add):
    # Only alter texels whose interpolated position is at the camera's first hit.
    seen = 0
    for j in range(len(add)):
        for i in range(len(add)):
            if owners[j,i]<0.: continue
            x,y,z = proj[j,i]
            if min(x,y)<0 or max(x,y)>=len(dep)-1: continue
            a,b = int(x), int(y)
            fx,fy = x-a,y-b
            if weights[b,a] <= 0.: continue
            z0 = (1-fx)*dep[b,a]+fx*dep[b,a+1]
            z1 = (1-fx)*dep[b+1,a]+fx*dep[b+1,a+1]
            if abs(z-((1-fy)*z0+fy*z1))>1.1: continue
            seen += 1
            for c in range(3):
                v0 = (1-fx)*delta[b,a,c]+fx*delta[b,a+1,c]
                v1 = (1-fx)*delta[b+1,a,c]+fx*delta[b+1,a+1,c]
                add[j,i,c] += ((1-fy)*v0+fy*v1)
    return seen

@njit(cache=True)
def gutter(add, owners, count):
    # Propagate the paint residual alone into UV gutters. Never overwrite an
    # occupied or ambiguous texel even if it was invisible to the projector.
    w = len(add)
    for step in range(count):
        for y in range(1,w-1):
            for x in range(1,w-1):
                if owners[y,x]>-1e6: continue
                for a,b in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                    if 0.<=owners[b,a]<=step+1:
                        owners[y,x]=step+2
                        for k in range(3):
                            add[y,x,k]=add[b,a,k]
                        break

def proof(name,pos,norms,uv,faces,base,finished):
    rows = []
    stats = []
    for yaw in (0,34,180):
        pose = list(POSE[name])
        pose[0] += yaw
        if yaw:
            bounds = pos @ matrix(*pose[:2]).T
            lo,hi = bounds[:,:2].min(0),bounds[:,:2].max(0)
            pose[2] = .91/max(hi-lo)
            pose[3:] = .5-(hi+lo)*pose[2]/2
        dep,coords,nz,src = view(pos,norms,uv,faces,base,pose,1024)
        dst = paint(finished,coords)
        row = np.hstack([shade(dep,nz,im) for im in [src,dst]])
        rows.append(cv.resize(row,(1192,596),interpolation=cv.INTER_AREA))
        # Exclude interpolation differences from downsampling the source.
        error = cv.absdiff(paint(cv.resize(base,(4096,4096),interpolation=cv.INTER_CUBIC),coords),dst)
        err = np.max(error,axis=2)[dep>-1.e6]
        stats.append({'yaw_delta':yaw,'mean_peak_channel_difference':float(err.mean()),
                      'fraction_changed_over_4':float((err>4).mean())})
    cv.imwrite(str(WORK/(name+'_proof.jpg')),np.vstack(rows),[cv.IMWRITE_JPEG_QUALITY,97])
    return stats

def bake(name,ref,pos,norms,uv,faces,base):
    assert ref.shape==(2048,2048,3) and base.shape==ref.shape
    assert uv.min()>-.001 and uv.max()<1.001
    DEST.mkdir(exist_ok=True,parents=True)
    size = 4096
    uvp = np.column_stack((uv*size-.5,np.ones(len(pos),'f4')))
    add = np.zeros((size,size,3),'f4')
    report = {'subject':name, 'size':size, 'uv_set':0, 'encoding':'sRGB',
              'projection':'glTF +Y up, +Z front. Orthographic yaw and elevation in degrees, scale in image widths per unit, normalized origin.',
              'landmark_space':'640-square model pixels to 640-square reference pixels',
              'views':[], 'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                                         for p in [SRC/(name+'.png'),SRC/(name+'.glb')]}}
    for part in ([name,'Head'] if name=='Dew' else [name]):
        pose = POSE[part]
        dep,coords,nz,im = view(pos,norms,uv,faces,base,pose,len(ref))
        delta,weight = transfer(part,ref,dep,nz,im)
        owners,proj = raster(uvp,faces,project(pos,pose,len(ref)),size,True)
        seen = stamp(owners,proj,dep,delta,weight,add)
        report['views'].append({'part':part,'pose':pose,'landmarks':LANDMARKS[part],
                                'texels_projected':seen})
        del proj,dep,coords,nz,im,delta,weight
    report['ambiguous_texels'] = int(np.count_nonzero(owners==-1))
    valid = owners>0.
    report['uv_texels'] = int(valid.sum())
    report['uv_fraction_changed_over_4'] = float(np.mean(np.max(np.abs(add[valid]),axis=1)>4))
    gutter(add,owners,5)
    del owners,valid
    result = cv.resize(base,(size,size),interpolation=cv.INTER_CUBIC)
    for y in range(0,size,256):
        result[y:y+256] = byte(result[y:y+256]+add[y:y+256])
    del add
    report['proof'] = proof(name,pos,norms,uv,faces,base,result)
    out = DEST / (name+'.png')
    tmp = WORK / (name+'_write.png')
    if not cv.imwrite(str(tmp),result,[cv.IMWRITE_PNG_COMPRESSION,2]):
        raise RuntimeError('PNG write failed')
    assert np.array_equal(cv.imread(str(tmp)),result)
    report['output_sha256'] = hashlib.sha256(tmp.read_bytes()).hexdigest()
    tmp.replace(out)
    out.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(name,report['uv_fraction_changed_over_4'],report['proof'],flush=True)


# Manual calibration only applies to these input pairs. A regenerated source
# needs fresh correspondences even if the replacement has the same filename.
ANCHORS = {
    'Dew':    ('2f83e3043e0aa47d', '5e7f12bbed066364'),
    'Sweep':  ('90abd163fff2d9fa', '40882dc6369cc1f4'),
    'Porter': ('6cd81ba1d7bfa28f', 'a73fd0f941372ae7'),
    'Mole':   ('a67cd95ae513fb58', 'aa28d1340088dd8d'),
}

def check_pair(name):
    for suffix, prefix in zip(('.png','.glb'),ANCHORS[name]):
        path = SRC / (name+suffix)
        if not hashlib.sha256(path.read_bytes()).hexdigest().startswith(prefix):
            raise ValueError(f'{path.name} changed. Recalibrate the pose and landmarks before using this bake.')

def verify(name, data):
    path = DEST / (name+'.png')
    report = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    for line in report['input_sha256']:
        if hashlib.sha256((SRC/line).read_bytes()).hexdigest()!=report['input_sha256'][line]:
            raise ValueError(f'{line} differs from baked input')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=report['output_sha256']:
        raise ValueError(f'{path.name} differs from baked output')
    out = cv.imread(str(path),cv.IMREAD_UNCHANGED)
    if out.shape!=(4096,4096,3) or out.dtype!=np.uint8:
        raise ValueError(f'Invalid base color encoding for {name}')
    views = proof(name,*data,out)
    changed = [v['fraction_changed_over_4'] for v in views]
    # Loose regression sentinels for these four audited views. A different
    # artwork or pose calls for a new check at grazing and opposing angles.
    if changed[0]<.6 or changed[1]<.45 or changed[2]>.01:
        raise ValueError(f'Inspect visibility for {name}: {changed}')
    print(name,'verified. Visible changes at 0, +34, +180 deg',
          ' / '.join(format(v,'.2%') for v in changed))
    return out

def comparison(name, data, new):
    # A neutral diagnostic camera on the original triangles, with no engine,
    # rig, shadows from the level or material response baked into the PNG.
    from PIL import Image, ImageDraw, ImageFont
    pose = list(POSE[name])
    if name=='Dew': pose[0]=31.
    dep,coords,nz,original = view(*data,pose,1536)
    x,y,w,h = cv.boundingRect(np.uint8(dep>-1.e6))
    light = [shade(dep,nz,img) for img in (original,paint(new,coords))]
    row = Image.new('RGB',(1440,636),(224,222,216))
    draw = ImageDraw.Draw(row)
    try:
        title = ImageFont.truetype('segoeui.ttf',28)
        caption = ImageFont.truetype('segoeui.ttf',20)
    except OSError:
        title=caption=ImageFont.load_default()
    draw.text((32,18),name,font=title,fill=(40,41,42))
    draw.line((32,68,1408,68),fill=(175,170,161))
    for i,im in enumerate(light):
        im[dep<-1.e6] = (216,222,224)
        crop = Image.fromarray(cv.cvtColor(im[y:y+h,x:x+w],cv.COLOR_BGR2RGB))
        crop.thumbnail((676,490),Image.Resampling.LANCZOS)
        cx = 360+i*720
        row.paste(crop,(cx-crop.width//2,328-crop.height//2))
        label = ('Original base color','UV bake from reference')[i]
        draw.text((cx,603),label,anchor='mm',font=caption,fill=(61,61,58))
    return row

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names',nargs='*')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--calibrate',action='store_true',help='Estimate camera and inspect the landmark grid without baking.')
    group.add_argument('--verify',action='store_true',help='Verify hashes and rerender all proof angles without baking.')
    group.add_argument('--compare',action='store_true',help='Verify and make a side-by-side CPU preview in Saved/WorksBake (requires Pillow).')
    args = parser.parse_args()
    rows = []
    for subject in args.names or NAMES:
        if subject not in NAMES: parser.error(subject)
        if not args.calibrate: check_pair(subject)
        ref = cv.imread(str(SRC / (subject+'.png')))
        data = glb(SRC / (subject+'.glb'))
        if args.calibrate:
            align(subject,ref,*data)
            calibrate(subject,ref,POSE[subject],*data)
        elif args.verify or args.compare:
            result = verify(subject,data)
            if args.compare: rows.append(comparison(subject,data,result))
        else:
            bake(subject,ref,*data)
    if rows:
        from PIL import Image
        sheet = Image.new('RGB',(rows[0].width,sum(r.height for r in rows)))
        for j,row in enumerate(rows): sheet.paste(row,(0,j*row.height))
        sheet.save(WORK/'Comparison.jpg',quality=96,subsampling=0)

