"""Compile Source/Torrid/CoatEase.h without Unreal and check it: python3 Tools/test_coat_ease.py [folder with coat arrays]

Without arguments it uses a made-up tube. With a folder it reads V.f64, T.u32, W.f32 and size.txt (vertices, triangles,
bones, then three numbers per arm joint) and writes the eased weights to out.f32.
"""
from pathlib import Path
import os,shutil,subprocess,sys,tempfile
import numpy as np
R=Path(__file__).resolve().parents[1]
MAIN=r'''
#include "CoatEase.h"
#include <chrono>
#include <cstdio>
#include <string>
template<class T> std::vector<T> Read(const std::string& P,size_t N){std::vector<T> V(N);FILE* F=fopen(P.c_str(),"rb");if(!F||fread(V.data(),sizeof(T),N,F)!=N)exit(2);fclose(F);return V;}
int main(int,char** A)
{
    const std::string D=std::string(A[1])+"/";FILE* F=fopen((D+"size.txt").c_str(),"r");int N,M,B;if(!F||fscanf(F,"%d %d %d",&N,&M,&B)!=3)return 2;
    std::vector<CoatEase::FArm> Arms;CoatEase::FArm J;while(fscanf(F,"%lf %lf %lf",J.Joint,J.Joint+1,J.Joint+2)==3)Arms.push_back(J);
    auto V=Read<double>(D+"V.f64",size_t(N)*3);auto T=Read<uint32_t>(D+"T.u32",size_t(M)*3);auto W=Read<float>(D+"W.f32",size_t(N)*B);
    const auto Start=std::chrono::steady_clock::now();const int C=CoatEase::Smooth(V,T,B,Arms,W);
    const double Ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-Start).count();
    std::vector<std::pair<int,int>> S;int Bad=0;for(int I=0;I<N;++I){CoatEase::Steps(&W[size_t(I)*B],B,S);int Sum=0;for(auto& E:S){Sum+=E.second;Bad+=E.second<1||E.second>255;}Bad+=Sum!=255||S.size()>4;}
    F=fopen((D+"out.f32").c_str(),"wb");fwrite(W.data(),4,W.size(),F);fclose(F);printf("%d %d %.0f\n",C,Bad,Ms);
}'''
def run(folder):
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);(t/'main.cpp').write_text(MAIN);cxx=os.environ.get('CXX') or shutil.which('g++') or shutil.which('clang++')
        subprocess.run([cxx,'-std=c++20','-O2','-Wall','-Werror','-I',str(R/'Source/Torrid'),str(t/'main.cpp'),'-o',str(t/'ease')],check=True)
        return [int(x) for x in subprocess.run([str(t/'ease'),str(folder)],check=True,capture_output=True,text=True).stdout.split()]
def write(folder,V,T,W,joints):
    folder=Path(folder);V.astype('f8').tofile(folder/'V.f64');T.astype('u4').tofile(folder/'T.u32');W.astype('f4').tofile(folder/'W.f32')
    (folder/'size.txt').write_text(f'{len(V)} {len(T)} {W.shape[1]}\n'+'\n'.join(' '.join(map(str,j)) for j in joints))
def tube():
    a,z=np.meshgrid(np.arange(48)*2*np.pi/48,np.linspace(60,170,56));V=np.c_[(20*np.cos(a)).ravel(),(12*np.sin(a)).ravel(),z.ravel()]
    q=np.arange(48*56).reshape(56,48);n=np.roll(q,-1,1);T=np.r_[np.c_[q[:-1].ravel(),n[:-1].ravel(),q[1:].ravel()],np.c_[n[:-1].ravel(),n[1:].ravel(),q[1:].ravel()]]
    W=np.zeros((len(V),6));arm=V[:,2]>125;W[~arm,0]=1;W[arm&(V[:,0]<0),1]=1;W[arm&(V[:,0]>=0),2]=1
    # Cut it like a rendered mesh: every triangle row gets its own copy of the vertices.
    return V[T].reshape(-1,3),np.arange(T.size).reshape(-1,3),W[T].reshape(-1,6)
if __name__=='__main__':
    if len(sys.argv)>1:print('changed, bad rows, ms:',*run(sys.argv[1]));raise SystemExit
    with tempfile.TemporaryDirectory() as t:
        V,T,W=tube();joints=[(-19,-1,141),(19,-1,141)];write(t,V,T,W,joints);count,bad,_=run(t);O=np.fromfile(Path(t)/'out.f32','f4').reshape(W.shape)
        moved=np.abs(O-W).max(1)>1e-6;E=np.r_[T[:,[0,1]],T[:,[1,2]]]
        assert count and not bad and np.abs(O.sum(1)-1).max()<1e-5 and O.min()>=0 and ((O>0).sum(1)<=4).all()
        assert not moved[np.abs(V[:,2]-125)>22/.8+.1].any(),'changed something outside the region'
        side=np.abs(V[:,0])>15;j=lambda X:np.abs(X[E[:,0]]-X[E[:,1]]).sum(1)[side[E].all(1)].max()/2
        assert j(O)<.4<j(W),(j(O),j(W))
        _,p=np.unique(V.round(6),axis=0,return_inverse=True);p=p.ravel();lo=np.full((p.max()+1,6),9.);hi=-lo;np.minimum.at(lo,p,O);np.maximum.at(hi,p,O)
        assert (hi-lo).max()==0,'the mesh would tear where it is cut'
    print('PASS CoatEase.h')
