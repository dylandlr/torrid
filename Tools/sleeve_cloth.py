"""Compiles the game's own SleeveCloth.h and lets Python and Blender drive it."""
import ctypes,subprocess,tempfile,atexit,shutil,os
from pathlib import Path
import numpy as np
SOURCE=Path(__file__).resolve().parents[1]/'Source/Torrid'
CODE=r'''
#include "SleeveCloth.h"
using namespace SleeveCloth;
static FArm In(const double* A){FArm O;for(int I=0;I<Bones;++I){const double* B=A+7*I;O.B[I]={{B[0],B[1],B[2]},{B[3],B[4],B[5],B[6]}};}return O;}
extern "C"{
void* make(const double* Arm,int Right){auto* S=new FSleeve;if(!S->Bind(In(Arm),{Right?1.:-1.,0,0})){delete S;return nullptr;}return S;}
int rings(){return Rings;}int around(){return Around;}int cuff(){return CuffAt;}void ring_s(double* O){for(int I=0;I<Rings;++I)O[I]=RingS[I];}
double skin(double S,double A){return Skin(S,A);}double cloth(double S,double A){return Cloth(S,A);}double bent(double S){return Bent(S);}
double from_joint(void* S,double D){return static_cast<FSleeve*>(S)->Line.FromJoint(D);}
void place(void* S,double At,double A,double R,double* O){auto* F=static_cast<FSleeve*>(S);const V P=F->Line.Place(At,A,R,F->Mirror);O[0]=P.X;O[1]=P.Y;O[2]=P.Z;}
void line(void* S,double At,double* O){auto* F=static_cast<FSleeve*>(S);V C,T,N;F->Line.At(At,C,T,N);const V B=F->Line.Side*F->Mirror;const V* X[]={&C,&T,&N,&B};for(int I=0;I<4;++I){O[3*I]=X[I]->X;O[3*I+1]=X[I]->Y;O[3*I+2]=X[I]->Z;}}
void home(void* S,double* O){auto* F=static_cast<FSleeve*>(S);for(int I=0;I<Num;++I){O[3*I]=F->Home[I].X;O[3*I+1]=F->Home[I].Y;O[3*I+2]=F->Home[I].Z;}}
void step(void* S,const double* Arm,const double* Down,double Dt,const double* Carry){static_cast<FSleeve*>(S)->Step(In(Arm),{Down[0],Down[1],Down[2]},Dt,Carry?Q{Carry[0],Carry[1],Carry[2],Carry[3]}:Q{},Carry?V{Carry[4],Carry[5],Carry[6]}:V{});}
void get(void* S,double* O){auto* F=static_cast<FSleeve*>(S);for(int I=0;I<Num;++I){double* B=O+7*I;B[0]=F->Shown[I].X;B[1]=F->Shown[I].Y;B[2]=F->Shown[I].Z;B[3]=F->Turn[I].X;B[4]=F->Turn[I].Y;B[5]=F->Turn[I].Z;B[6]=F->Turn[I].W;}}
void set(void* S,int K,double X){auto& C=static_cast<FSleeve*>(S)->Set;double* A[]={&C.Gravity,&C.Drag,&C.Grip,&C.Slack,&C.Reach,&C.Lag,&C.Bend,&C.Shear,&C.Rate,&C.Gather,&C.Swell,&C.Strap,&C.Hem,&C.Round};*A[K]=X;}
void forget(void* S){static_cast<FSleeve*>(S)->Woken=false;}
void drop(void* S){delete static_cast<FSleeve*>(S);}
}
extern "C" double flesh(double S,double A){return SleeveCloth::Flesh(S,A);}
'''
folder=tempfile.mkdtemp();atexit.register(shutil.rmtree,folder,True)
(Path(folder)/'sleeve.cpp').write_text(CODE)
subprocess.run([os.environ.get('CXX','g++'),*os.environ.get('CXXFLAGS','').split(),'-std=c++20','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(SOURCE),folder+'/sleeve.cpp','-o',folder+'/libsleeve.so'],check=True)
D=ctypes.c_double;P=ctypes.c_void_p;L=ctypes.CDLL(folder+'/libsleeve.so')
for f,r,a in(('make',P,[P,ctypes.c_int]),('ring_s',None,[P]),('skin',D,[D,D]),('cloth',D,[D,D]),('flesh',D,[D,D]),('bent',D,[D]),('from_joint',D,[P,D]),('place',None,[P,D,D,D,P]),('line',None,[P,D,P]),('home',None,[P,P]),('step',None,[P,P,P,D,P]),('get',None,[P,P]),('set',None,[P,ctypes.c_int,D]),('forget',None,[P]),('drop',None,[P])):
    x=getattr(L,f);x.restype=r;x.argtypes=a
RN,AN,CUFF=L.rings(),L.around(),L.cuff();RS=np.zeros(RN);L.ring_s(RS.ctypes.data)
FIRM=(0,);NAMES=('upperarm','lowerarm','twist_01','twist_02','hand')
class Sleeve:
    def __init__(s,arm,right):s.h=L.make(np.ascontiguousarray(arm,float).ctypes.data,right);assert s.h
    def place(s,S,A,R):o=np.zeros(3);L.place(s.h,S,A,R,o.ctypes.data);return o
    def line(s,S):o=np.zeros((4,3));L.line(s.h,S,o.ctypes.data);return o
    def home(s):o=np.zeros((RN*AN,3));L.home(s.h,o.ctypes.data);return o
    def step(s,arm,down,dt,carry=None):
        a=np.ascontiguousarray(arm,float);d=np.array(down,float);c=None if carry is None else np.array(carry,float);L.step(s.h,a.ctypes.data,d.ctypes.data,dt,None if c is None else c.ctypes.data)
    def get(s):o=np.zeros((RN*AN,7));L.get(s.h,o.ctypes.data);return o
def arm_of(M):
    """7 numbers a bone: position, then x y z w."""
    o=[]
    for m in M:q=m.to_quaternion();t=m.translation;o.append([*t,q.x,q.y,q.z,q.w])
    return np.array(o)
