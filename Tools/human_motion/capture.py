"""Read motion capture as joint positions. Metres, +Y up, 60 frames a second.

Every source, real or authored, is reduced to the same joints. The scorer sees only these, so it can
compare a real person with a game character without knowing which is which."""
import json,struct
import numpy as np

JOINTS=['pelvis','hip_L','knee_L','ankle_L','ball_L','tip_L','hip_R','knee_R','ankle_R','ball_R','tip_R',
        'waist','thorax','neck','head','shoulder_L','elbow_L','wrist_L','shoulder_R','elbow_R','wrist_R',
        'face','chest','hand_L','hand_R']           # the last four are used to build motion, never to score it
J={n:i for i,n in enumerate(JOINTS)}
CMU=['root','lfemur','ltibia','lfoot','ltoes','ltoes_end','rfemur','rtibia','rfoot','rtoes','rtoes_end',
     'lowerback','thorax','lowerneck','head_end','lhumerus','lradius','lwrist','rhumerus','rradius','rwrist',
     'face','chest','lfingers','rfingers']
TURNS=['root','upperback','thorax','lowerneck','head','lclavicle','rclavicle']   # upright in the rest pose, so these carry over
WIDTH={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}

def matrices(q):
    x,y,z,w=np.moveaxis(q/np.linalg.norm(q,axis=-1,keepdims=True),-1,0)
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),
                     2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(q.shape[:-1]+(3,3))

def glb(path,turns=False):
    raw=open(path,'rb').read()
    n=struct.unpack('<I',raw[12:16])[0]
    doc,data=json.loads(raw[20:20+n]),raw[28+n:]
    def read(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126 and 'byteStride' not in v
        k=WIDTH[a['type']]
        return np.frombuffer(data,'<f4',a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).astype(float)
    nodes=doc['nodes'];anim=doc['animations'][0]
    tracks={}
    for c in anim['channels']:
        s=anim['samplers'][c['sampler']]
        tracks[c['target']['node'],c['target']['path']]=(read(s['input'])[:,0],read(s['output']))
    end=max(t[0][-1] for t in tracks.values())
    time=np.arange(int(round(end*60))+1)/60
    def sample(i,path,rest):
        if (i,path) not in tracks:return np.tile(np.array(rest,float),(len(time),1))
        t,v=tracks[i,path]
        if path=='rotation':
            v=v.copy()
            for k in range(1,len(v)):
                if v[k]@v[k-1]<0:v[k]*=-1
        return np.stack([np.interp(time,t,v[:,k]) for k in range(v.shape[1])],1)
    world,turned={},{}
    def walk(i,P,R):
        n=nodes[i]
        p=P+np.einsum('tij,tj->ti',R,sample(i,'translation',n.get('translation',[0,0,0])))
        r=R@matrices(sample(i,'rotation',n.get('rotation',[0,0,0,1])))
        world[n['name']]=p
        if n['name'] in TURNS:turned[n['name']]=r
        if n['name'] in ('head','thorax'):world['face' if n['name']=='head' else 'chest']=p+r[:,:,2]*.1
        for c in n.get('children') or []:walk(c,p,r)
    walk(doc['scenes'][0]['nodes'][0],np.zeros((len(time),3)),np.tile(np.eye(3),(len(time),1,1)))
    P=np.stack([world[n] for n in CMU],1)
    return (P,np.stack([turned[n] for n in TURNS],1)) if turns else P
