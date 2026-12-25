"""The Dryhands' geared walk as joint positions, from the game's own WinderGait.h (compiled with g++)."""
import ctypes,hashlib,subprocess,tempfile
from pathlib import Path
import numpy as np
import capture
SRC=Path(__file__).resolve().parents[2]/'Source/Torrid/WinderGait.h'
def gait():
    code=f'''#include "{SRC}"
using namespace WinderGait;extern "C" void pose(double A,double S,double*o){{auto T=Trunk(A,S);double v[]={{T.X,T.Y,T.Z,T.Pitch,T.Yaw,T.Roll,Arm(A,-1),Arm(A,1),ElbowLock,0,0,0,0}};
for(int i=0;i<2;i++){{double P=Part(A+(i?0.:.5));auto F=Sole((P-Lift0)/(1-Lift0));v[9+2*i]=F.Across;v[10+2*i]=F.Lift;}}for(int i=0;i<13;i++)o[i]=v[i];}}'''
    so=Path(tempfile.gettempdir())/f'windergait_{hashlib.sha1(code.encode()+SRC.read_bytes()).hexdigest()[:12]}.so'
    if not so.exists():subprocess.run(['g++','-shared','-fPIC','-O1','-Wall','-Werror','-x','c++','-','-o',so],input=code.encode(),check=True)
    f=ctypes.CDLL(str(so)).pose;f.argtypes=[ctypes.c_double,ctypes.c_double,ctypes.POINTER(ctypes.c_double)]
    def pose(A,stride):
        o=(ctypes.c_double*13)();f(A,stride,o);return np.array(o)
    return pose
def rot(pitch,yaw,roll):
    """pitch forward, yaw to the right, roll to the right; x ahead, y right, z up"""
    p,y,r=np.radians([pitch,yaw,roll]);c,s=np.cos,np.sin
    return np.array([[c(y),-s(y),0],[s(y),c(y),0],[0,0,1]])@np.array([[c(p),0,s(p)],[0,1,0],[-s(p),0,c(p)]])@np.array([[1,0,0],[0,c(r),s(r)],[0,-s(r),c(r)]])
CENTRE=.258      # Citizens.cpp: how far ahead of the hips a foot lands, in strides
def walk(mps=1.12,stride=112.5,cycles=8,fps=60.):
    pose=gait();n=stride/100/mps*fps;T=int(cycles*n);out=np.zeros((T,len(capture.JOINTS),3))
    for t in range(T):
        A=t/n;o=pose(A,stride);R=rot(-o[3],o[4],o[5]);way=A*stride
        root=np.array([way+o[0],o[1],93.1+o[2]]);feet=[]
        for i,sg in((0,-1),(1,1)):
            ph=(A+(0 if i else .5))%1;at=way+(CENTRE-ph)*stride+o[9+2*i]*stride
            feet.append(np.array([at,sg*8.3,7.7+o[10+2*i]]))
        hips=[root+R@np.array([0,sg*8.16,0]) for sg in(-1,1)]
        for h,f in zip(hips,feet):root[2]-=max(0,h[2]-f[2]-np.sqrt(max(0,86.1**2-((f-h)[:2]**2).sum())))   # never past a straight leg
        P={'pelvis':root,'waist':root+R@[0,0,14],'thorax':root+R@[0,0,32],'neck':root+R@[0,0,55]}
        P['chest']=P['thorax']+R@[10,0,0];P['head']=P['neck']+[0,0,30.];P['face']=P['head']+[10.,0,0]       # the head is carried level
        for i,(S,sg) in enumerate((('R',1),('L',-1))):
            f=feet[1 if sg>0 else 0];h=root+R@np.array([0,sg*8.16,0]);d=f-h;L=min(np.linalg.norm(d),86.29);d/=np.linalg.norm(d)
            a=(43.5**2-42.8**2+L*L)/(2*L);b=np.array([1.,sg*.095,0]);b-=d*(b@d);b/=np.linalg.norm(b)
            P['hip_'+S]=h;P['knee_'+S]=h+d*a+b*np.sqrt(max(0,43.5**2-a*a));P['ankle_'+S]=h+d*L
            P['ball_'+S]=P['ankle_'+S]+[12,0,-6.];P['tip_'+S]=P['ball_'+S]+[8,0,0]
            sh=root+R@np.array([0,sg*17.15,44.5]);u=np.radians(o[7 if sg>0 else 6]);e=u+np.radians(o[8]);ou=np.radians(9)*sg
            w=lambda q:R@np.array([np.sin(q)*np.cos(ou),np.sin(ou),-np.cos(q)*np.cos(ou)])
            P['shoulder_'+S]=sh;P['elbow_'+S]=sh+29.5*w(u);P['wrist_'+S]=P['elbow_'+S]+26.5*w(e);P['hand_'+S]=P['wrist_'+S]+9*w(e)
        out[t]=[P[j] for j in capture.JOINTS]
    return np.stack([-out[...,1],out[...,2],out[...,0]],-1)/100
