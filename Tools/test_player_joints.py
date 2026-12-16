"""Verify joint compensation against the exported rigs, poses and normalized skin weights."""
from pathlib import Path
import json,struct
import numpy as np
from scipy.spatial.transform import Rotation
R=Path(__file__).resolve().parents[1]

def read_glb(path):
    with path.open('rb') as f:
        _,_,_,size,_=struct.unpack('<5I',f.read(20))
        d=json.loads(f.read(size));f.read(8);data=f.read()
    def arr(i):
        a=d['accessors'][i]
        v=d['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v
        dims={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        return np.frombuffer(data,offset=v.get('byteOffset',0)+a.get('byteOffset',0),
            count=a['count']*dims,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]).reshape(-1,dims).astype(float)
    return d,arr

def clips(d,arr):
    nodes=d['nodes']
    for a in d['animations']:
        tracks={}
        for ch in a['channels']:
            n=nodes[ch['target']['node']]
            key=ch['target']['path']
            values=arr(a['samplers'][ch['sampler']]['output'])
            if key=='rotation':values=Rotation.from_quat(values)
            tracks.setdefault(n['name'],{})[key]=values
        yield a['name'].removeprefix('A_Rigger_'),tracks

def rotation(q):
    return Rotation.from_quat(q)
def unit(a):
    return a/np.linalg.norm(a,axis=-1,keepdims=True)
def swing(delta,axis):
    return np.degrees(np.arccos(np.clip(delta.apply(axis)@axis,-1.,1.)))
def roll(delta,axis):
    q=delta.as_quat();v=q[:,:3]@axis;w=q[:,3]
    return 2*v*w/np.maximum(.015625,w*w+v*v)
def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u*u*(3-2*u)
def radial(b,c,axis,x):
    ratio=1+(1-axis*axis)*x[:,None]
    b['scale']*=ratio
    for k in c:
        k['translation']/=ratio
        k['scale']/=ratio
def share(b,c,rad):
    axis=unit(b['scale']*c['translation'])
    twist=Rotation.from_rotvec(axis*rad[:,None])
    b['rotation']=b['rotation']*twist
    c['rotation']=twist.inv()*c['rotation']

def solve(t,ref,s):
    u,l,h,f,k,a,p=[t[k+s] for k in ('upper','lower','hand','thigh','shin','foot','patella')]
    ur,lr,hr,fr,kr,ar,pr=[ref[k+s] for k in ('upper','lower','hand','thigh','shin','foot','patella')]
    ua,la,fa,ka=[unit(x['translation']) for x in (lr,hr,kr,ar)]
    elbow=lr['rotation'].inv()*l['rotation']
    knee=kr['rotation'].inv()*k['rotation']
    wrist=h['rotation']*hr['rotation'].inv()
    e=swing(elbow,la);g=swing(knee,ka)
    curl=smooth(18,112,e);bend=smooth(15,105,g)
    arm_roll=.24*roll(elbow,la);wrist_roll=.31*roll(wrist,la)
    share(u,l,arm_roll);share(l,h,wrist_roll)
    radial(u,[l],ua,.064*curl)
    radial(l,[h],la,.021*curl)
    half=Rotation.from_rotvec((k['rotation']*kr['rotation'].inv()).as_rotvec()*.48)
    offset=pr['translation']-kr['translation']
    slide=(half.apply(offset)-offset)*(.55*bend[:,None])
    slide-=unit(half.apply(offset))*(.48*bend**2)[:,None]
    p['translation']+=slide
    current=p['rotation']
    p['rotation']=current*Rotation.from_rotvec((current.inv()*half*pr['rotation']).as_rotvec()*bend[:,None])
    radial(f,[k,p],fa,.035*bend)
    radial(k,[a],ka,.013*bend)
    return e,g,np.degrees(np.maximum(abs(arm_roll),abs(wrist_roll))),np.linalg.norm(slide,axis=1)

def component(pose,nodes):
    # Unreal composes poseable mesh transforms as per-axis scales, not nested
    # matrix shear. Use the same math here to verify the child cancellations.
    world={}
    def walk(i,par=None):
        node=nodes[i];key=node['name']
        row=pose[key]
        p,r,s=row['translation'],row['rotation'],row['scale']
        if par is not None:
            p0,r0,s0=par
            p,r,s=p0+r0.apply(p*s0),r0*r,s*s0
        world[key]=(p,r,s)
        for child in node.get('children',[]):walk(child,world[key])
    walk(next(i for i,n in enumerate(nodes) if n['name']=='root'))
    return world

def rings(d,arr,mesh,j1,j2):
    names=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
    points=[];weights=[]
    for primitive in next(x for x in d['meshes'] if x['name']=='SK_Rigger_'+mesh)['primitives']:
        a=primitive['attributes']
        v=arr(a['POSITION']);j=arr(a['JOINTS_0']);w=arr(a['WEIGHTS_0'])
        blend=np.stack([np.sum(w*(j==names.index(k)),axis=1) for k in (j1,j2)],axis=1)
        keep=(blend.min(axis=1)>.29)&(np.abs(blend.sum(axis=1)-1.)<.001)
        points.append(v[keep]);weights.append(blend[keep])
    return np.concatenate(points),np.concatenate(weights)

def radius(points,weights,j1,j2,bind,world,index):
    # RMS radius of vertices genuinely shared by both deformers relative
    # to the joint pivot. A proxy for sleeve/pant collapse, not body volume.
    result=np.zeros_like(points)
    for i,key in enumerate((j1,j2)):
        center,r,s=bind[key]
        p0=r.inv().apply(points-center)/s
        p,q,z=world[key]
        result+=(p[index]+q[index].apply(z[index]*p0))*weights[:,i:i+1]
    return np.sqrt(np.mean(np.sum((result-world[j2][0][index])**2,axis=1)))

def clearance(d,arr,bind,world,index,s):
    # Forward-facing part of the leather knee cover versus the trouser material.
    # Use polar rays from the knee center. Compare with nearby angular samples.
    from scipy.spatial import cKDTree
    names=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
    rays={}
    for mesh in ('Legs','Hide'):
        results=[]
        for primitive in next(x for x in d['meshes'] if x['name']=='SK_Rigger_'+mesh)['primitives']:
            a=primitive['attributes']
            v=arr(a['POSITION']);j=arr(a['JOINTS_0']);w=arr(a['WEIGHTS_0'])
            keys=['patella'+s,'thigh'+s,'shin'+s]
            blend=np.stack([np.sum(w*(j==names.index(k)),axis=1) for k in keys],axis=1)
            keep=blend[:,0]>.80 if mesh=='Hide' else (blend[:,0]<1e-6)&(blend.sum(axis=1)>.999)&(np.abs(v[:,1]-49)<18)
            pts=v[keep]
            result=np.zeros_like(pts)
            for i,key in enumerate(keys):
                center,r,size=bind[key]
                p0=r.inv().apply(pts-center)/size
                p,q,z=world[key]
                result+=(p[index]+q[index].apply(z[index]*p0))*blend[keep,i:i+1]
            results.append(result-world['shin'+s][0][index])
        rays[mesh]=np.concatenate(results)
    pad=rays['Hide'];pants=rays['Legs']
    dist,idx=cKDTree(unit(pants)).query(unit(pad))
    delta=np.linalg.norm(pad,axis=1)-np.linalg.norm(pants[idx],axis=1)
    return np.round(np.percentile(delta[dist<.18],[0,5,50,95,100]),3)

def verify(ed):
    d,arr=read_glb(R/'Previews'/ed/'Unhood.glb')
    nodes=d['nodes']
    ref={n['name']:dict(rotation=rotation(n.get('rotation',[0,0,0,1])),translation=np.asarray(n.get('translation',[0,0,0]),float),
                    scale=np.asarray(n.get('scale',[1,1,1]),float)) for n in nodes}
    bind=component(ref,nodes)
    assert len(bind)==64
    rows={};worst=0.
    for clip,pose in clips(d,arr):
        n=max(len(v) for k in pose.values() for v in k.values())
        for track in pose.values():
            for key,x in track.items():
                if len(x)==n:continue
                vec=x.as_quat() if key=='rotation' else x
                assert np.allclose(vec,vec[0],atol=1.e-4)
                vals=np.tile(vec[0],(n,1))
                track[key]=rotation(vals) if key=='rotation' else vals
        original=component(pose,nodes)
        info=[solve(pose,ref,s) for s in ('_L','_R')]
        corrected=component(pose,nodes)
        drift=0.;angle=0.
        for s in ('_L','_R'):
            for k in ('lower','hand','shin','foot','toe','digit1_2'):
                p,r,z=original[k+s];q,u,w=corrected[k+s]
                drift=max(drift,float(np.max(np.linalg.norm(p-q,axis=1))))
                if k in ('lower','shin'):continue
                angle=max(angle,float(np.max((r.inv()*u).magnitude())))
                assert np.allclose(z,w,atol=.0001)
        assert drift<.0001 and angle<.00001,(clip,drift,angle)
        worst=max(worst,drift)
        row={'frames':n,'target_drift_cm':drift,'target_error_radians':angle}
        for i,label in enumerate(('elbow_deg','knee_deg','roll_deg','pad_cm')):
            row[label]=round(float(np.max([side[i] for side in info])),4)
        assert row['pad_cm']<3.5 and row['roll_deg']<18.
        for i,(mesh,j1,j2) in enumerate((('Coat','upper','lower'),('Legs','thigh','shin'))):
            side=int(np.argmax([max(x[i]) for x in info]))
            index=int(np.argmax(info[side][i]))
            if info[side][i][index]<65:continue
            s=('_L','_R')[side]
            pts,w=rings(d,arr,mesh,j1+s,j2+s)
            assert len(w)>30
            before,after=[radius(pts,w,j1+s,j2+s,bind,world,index) for world in (original,corrected)]
            row[mesh]={'samples':len(w),'peak_frame':index,'before_cm':round(float(before),4),'after_cm':round(float(after),4)}
            if mesh=='Legs':
                gaps=np.asarray([clearance(d,arr,bind,corrected,f,side) for side in ('_L','_R') for f in range(n)])
                row['pad_gap_proxy_cm']={'min':float(gaps[:,0].min()),'max_median':float(gaps[:,2].max())}
                assert np.min(gaps)>0 and np.max(gaps[:,2])<2.6
            assert before<after<1.14*before,(clip,row[mesh])
        rows[clip]=row
        print(ed,clip,row)
    assert sum(row['frames'] for row in rows.values())==535
    assert rows['BodyExamine']['elbow_deg']>90 and rows['Sprint']['knee_deg']>80
    return dict(clips=rows,max_target_drift_cm=worst)

if __name__=='__main__':
    out={ed:verify(ed) for ed in ('Brine','Marl')}
    (R/'Previews'/'JointQA.json').write_text(json.dumps(out,indent=2))

