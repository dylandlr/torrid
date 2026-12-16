"""Read-only round-trip QA for Vey Foundry. Run python -B Tools/check_rigged.py [Dew ...].
Needs numpy and scipy. Compares every GLB sample with its WK03 in-game equivalent.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import struct
import sys
import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'Art/Service'
EXPORT = SRC / 'Rigged'
DATA = ROOT / 'Content/Models/Works'
C = np.array([[0.,1.,0.],[0.,0.,1.],[-1.,0.,0.]]) # game cm -> glTF axes
NAMES = ('Dew','Sweep','Porter','Mole')

def require(test, message):
    if not test: raise ValueError(message)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

class GLB:
    def __init__(self,path):
        raw = path.read_bytes()
        magic,version,total,size,chunk = struct.unpack_from('<4sIII4s',raw)
        require((magic,version,total,chunk)==(b'glTF',2,len(raw),b'JSON'),'invalid header')
        self.doc = json.loads(raw[20:20+size])
        self.bin = memoryview(raw)[size+28:]
        require(struct.unpack_from('<I4s',raw,size+20)==(len(self.bin),b'BIN\0'),'binary length')
        require(self.doc['buffers']==[{'byteLength':len(self.bin)}],'buffer mismatch')

    def buffer(self,k):
        view = self.doc['bufferViews'][k]
        off = view.get('byteOffset',0)
        end = off+view['byteLength']
        require(view['buffer']==0 and off%4==0 and end<=len(self.bin),'invalid bufferView')
        return self.bin[off:end]

    def read(self,k):
        a = self.doc['accessors'][k]
        n = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dt = {5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        x = np.frombuffer(self.buffer(a['bufferView']),dt).reshape(a['count'],n)
        require(np.isfinite(x).all(),f'accessor {k} not finite')
        if 'min' in a:
            require(np.allclose(x.min(0),a['min']) and np.allclose(x.max(0),a['max']),f'accessor {k} range')
        return x

def train(path):
    raw = path.read_bytes()
    magic,F,n,*mount = struct.unpack_from('<4sII4f',raw)
    require(magic==b'WK03' and F==240 and mount[-1]>0,'WK03 header')
    groups = []
    off = 28
    for _ in range(n):
        kind,nv,ni,move = struct.unpack_from('<4i',raw,off)
        off += 16
        v = np.frombuffer(raw,'<f4',nv*17,off).reshape(nv,17)
        off += 68*nv
        ix = np.frombuffer(raw,'<u4',ni,off).reshape(-1,3)
        off += 4*ni
        track = np.tile([0.,0.,0.,0.,0.,0.,1.,1.,1.,1.],(F+1,1))
        if move:
            track[:] = np.frombuffer(raw,'<f4',(F+1)*10,off).reshape(-1,10)
            off += 40*(F+1)
        require(ix.max()<nv and np.isfinite(v).all() and np.isfinite(track).all(),'bad train data')
        groups.append((kind,v,ix,move,track))
    require(off==len(raw),'WK03 trailing bytes')
    return F,groups

def animation(g,F):
    doc = g.doc
    anim, = doc['animations']
    result = {}
    for channel in anim['channels']:
        target = channel['target']
        key = target['node'],target['path']
        sampler = anim['samplers'][channel['sampler']]
        require(key not in result and sampler.get('interpolation','LINEAR')=='LINEAR','channel collision')
        times = g.read(sampler['input']).ravel()
        require(len(times)==F+1 and np.max(np.abs(times-np.arange(F+1)/60.))<2.e-7,'unexpected times')
        data = g.read(sampler['output'])
        require(len(data)==len(times),'key count')
        result[key] = data
    return result

def matrices(track):
    q = track[:,3:7]
    require(np.max(np.abs(np.linalg.norm(q,axis=1)-1))<1.e-5,'unnormalized quaternion')
    require(np.min(np.sum(q[1:]*q[:-1],axis=1))>=0.,'quaternion discontinuity')
    return Rotation.from_quat(q).as_matrix()*track[:,None,7:10]

def compare_uvs(name,uv_faces):
    # Preserve the complete set of texture triangles across articulation cuts.
    # Match centroids then compare all three corners, tolerating a V-axis
    # float32 round trip and index reordering from Blender's winding repair.
    from scipy.spatial import cKDTree
    original = GLB(SRC/(name+'.glb'))
    prim, = original.doc['meshes'][0]['primitives']
    uv = original.read(prim['attributes']['TEXCOORD_0']).astype(float)
    triangles = uv[original.read(prim['indices']).reshape(-1,3)]
    new = np.concatenate(uv_faces)
    require(new.shape==triangles.shape,'painted triangle count changed')
    dist,idx = cKDTree(triangles.mean(1)).query(new.mean(1))
    require(dist.max()<2.e-7 and np.unique(idx).size==len(new),'different UV triangle set')
    square = ((new[:,:,None,:]-triangles[idx,None,:,:])**2).sum(3)
    gap = np.sqrt(np.max(square.min(2)))
    require(gap<2.e-7,'changed UV corners')
    return gap

def check(name):
    out = EXPORT / name
    report = json.loads(out.with_suffix('.json').read_text())
    path = out.with_suffix('.glb')
    wk = DATA / (name+'.train')
    require(digest(path)==report['glb']['sha'] and digest(wk)==report['sha'],'stale export hashes')
    require(digest(SRC/(name+'.glb'))==report['original'],'changed source geometry')
    F,groups = train(wk)
    g = GLB(path)
    doc = g.doc
    mats = doc['materials']
    pbr = mats[0]['pbrMetallicRoughness']
    images = [pbr['baseColorTexture'],pbr['metallicRoughnessTexture'],mats[0]['normalTexture']]
    for link,k in zip(images,['Base','MR','Normal']):
        image = doc['images'][doc['textures'][link['index']]['source']]
        png = g.buffer(image['bufferView'])
        dim = 4096
        src = SRC/'Alloy'/(name+'_'+('Enamel' if k=='Base' else k)+'.png')
        require(link.get('texCoord',0)==0 and image['mimeType']=='image/png' and
                struct.unpack_from('>II',png,16)==(dim,dim),f'{k} resolution or UV set')
        require(sha256(png).hexdigest()==digest(src),f'{k} differs from {src.name}')
    nodes = doc['nodes']
    require(doc['scenes'][doc.get('scene',0)]['nodes']==[0] and nodes[0]['children']==[1,2],'scene root')
    require(len(groups)==len(nodes)-3==len(doc['meshes'])==len(report['groups']),'group count')
    require(all(not set(node).intersection(['matrix','rotation','translation','scale']) for node in nodes),'nonidentity bind')
    channels = animation(g,F)
    errors = dict(position=0.,normal=0.,unit=0.,orthogonal=0.,frame=0.,loop=0.)
    def track_error(key,data):
        errors[key] = max(errors[key],float(np.max(np.abs(data))))
    count = dict(moving=0,triangles=0,painted=0,degenerate=0,flipped=0,collapsed_uv=0,opposite_sign=0)
    uv_faces = []
    for i,(kind,v,ix,move,w) in enumerate(groups):
        idx = i+3
        node = nodes[idx]
        require(idx in nodes[2 if kind==2 else 1]['children'],f'group {i} parent')
        row = report['groups'][i]
        require((row['role'],row['vertices'],row['triangles'],row['animated'])==
                (kind,len(v),len(ix),bool(move)),f'group {i} counts')
        prims = doc['meshes'][node['mesh']]['primitives']
        attrs = prims[0]['attributes']
        require(all(p['attributes']==attrs and p.get('mode',4)==4 for p in prims),'split attributes')
        x,n = (g.read(attrs[k]).astype(float) for k in ('POSITION','NORMAL'))
        track_error('position',x-(v[:,:3] @ C.T)*.01)
        track_error('normal',n-v[:,3:6] @ C.T)
        track_error('unit',np.linalg.norm(n,axis=1)-1.)
        count['triangles'] += len(ix)
        seen = 0
        for p in prims:
            material = p['material']
            require((material==0)==(kind==0),'material type')
            ind = g.read(p['indices']).reshape(-1,3)
            expected = ix
            if material:
                metal = mats[material]['pbrMetallicRoughness']
                pigment = [*metal['baseColorFactor'][:3],metal['roughnessFactor'],metal['metallicFactor']]
                expected = ix[np.max(np.abs(v[ix[:,0],12:]-pigment),axis=1)<1.e-5]
                require(np.max(np.abs(v[ind,12:]-pigment))<1.e-5,'mixed pigments')
            require(np.array_equal(ind,expected),f'group {i} index mismatch')
            seen += len(ind)
        require(seen==len(ix),'omitted triangles')
        a,b,c = ix.T
        e1,e2 = x[b]-x[a],x[c]-x[a]
        face = np.cross(e1,e2)
        area = np.linalg.norm(face,axis=1)
        count['degenerate'] += int(np.sum(area<1.e-14))
        count['flipped'] += int(np.sum((face*n[ix].mean(1)).sum(1)<-area*1e-4))
        if not kind:
            count['painted'] += len(ix)
            uv,t = (g.read(attrs[k]).astype(float) for k in ('TEXCOORD_0','TANGENT'))
            require(np.array_equal(uv,v[:,6:8]) and uv.min()>=-.0001 and uv.max()<=1.0001,'UVs')
            require(np.array_equal(t[:,:3],v[:,8:11] @ C.T) and np.array_equal(t[:,3],-v[:,11]),'tangent basis')
            require(np.all(np.abs(t[:,3])==1.),'tangent sign')
            track_error('unit',np.linalg.norm(t[:,:3],axis=1)-1.)
            track_error('orthogonal',(n*t[:,:3]).sum(1))
            uv_faces.append(uv[ix])
            d1,d2 = uv[b]-uv[a],uv[c]-uv[a]
            determinant = d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
            count['collapsed_uv'] += int(np.sum(np.abs(determinant)<1.e-12))
            count['opposite_sign'] += int(np.sum(t[ix,3].mean(1)*determinant < -1.e-12))
        track = np.tile([0.,0.,0.,0.,0.,0.,1.,1.,1.,1.],(F+1,1))
        animated = False
        for k,l,r in [('translation',0,3),('rotation',3,7),('scale',7,10)]:
            if (idx,k) in channels:
                animated = True
                track[:,l:r] = channels.pop((idx,k))
        require(animated==bool(move),'missing animation')
        count['moving'] += int(animated)
        rot = matrices(track)
        tr = track[:,:3]
        track_error('frame',rot-C @ matrices(w) @ C.T)
        track_error('frame',tr-w[:,:3] @ C.T*.01)
        track_error('loop',rot[-1]-rot[0])
        track_error('loop',tr[-1]-tr[0])
    errors['source_uv'] = compare_uvs(name,uv_faces)
    require(not channels,'unused animation')
    print(name, f'{len(groups)} groups, {F+1} samples, 4096/4096/4096', count,flush=True)
    print('  max errors',', '.join(f'{k} {v:.3g}' for k,v in errors.items()),flush=True)
    require(max(errors.values())<2.e-5,'excess error')
    require(all(count[k]==0 for k in ('degenerate','flipped','collapsed_uv','opposite_sign')),'invalid geometry or tangent handedness')

if __name__=='__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('names',nargs='*')
    invalid = []
    for name in args.parse_args().names or NAMES:
        try:
            require(name in NAMES,'unknown asset')
            check(name)
        except Exception as exc:
            print(name,'FAILED',type(exc).__name__,str(exc),flush=True)
            invalid.append(name)
    sys.exit(int(bool(invalid)))
