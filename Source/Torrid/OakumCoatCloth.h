// Oakum's coat skirt as cloth. Plain C++ with no engine types, so the same file
// runs in the game and in Tools/oakum_coat. Units: cm, seconds. World space.
//
// About 280 particles sit in the middle of the coat's skirt, in three panels that
// share the waist. Extended position-based dynamics with small steps: stretch and
// shear along the weave, bending measured against the tailored shape, air drag on
// each particle, contact with measured leg and hip profiles, and the back flap
// kept outside the side panel it overlaps. One bone per particle skins the coat.
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

namespace OakumCoat
{
struct V3
{
    double x=0,y=0,z=0;
    V3()=default;
    V3(double X,double Y,double Z):x(X),y(Y),z(Z){}
    V3 operator+(const V3& o)const{return {x+o.x,y+o.y,z+o.z};}
    V3 operator-(const V3& o)const{return {x-o.x,y-o.y,z-o.z};}
    V3 operator*(double s)const{return {x*s,y*s,z*s};}
    V3& operator+=(const V3& o){x+=o.x;y+=o.y;z+=o.z;return *this;}
    V3& operator-=(const V3& o){x-=o.x;y-=o.y;z-=o.z;return *this;}
};
inline double Dot(const V3& a,const V3& b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V3 Cross(const V3& a,const V3& b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline double Len(const V3& a){return std::sqrt(Dot(a,a));}
inline V3 Unit(const V3& a,const V3& Else){const double L=Len(a);return L>1.e-9?a*(1./L):Else;}

struct Quat
{
    double x=0,y=0,z=0,w=1;
    V3 Turn(const V3& v)const{const V3 q(x,y,z);const V3 t=Cross(q,v)*2.;return v+t*w+Cross(q,t);}
    V3 Back(const V3& v)const{const V3 q(-x,-y,-z);const V3 t=Cross(q,v)*2.;return v+t*w+Cross(q,t);}
};
inline Quat Blend(const Quat& a,const Quat& b,double t)
{
    const double s=a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w<0?-1.:1.;
    Quat q{a.x+(s*b.x-a.x)*t,a.y+(s*b.y-a.y)*t,a.z+(s*b.z-a.z)*t,a.w+(s*b.w-a.w)*t};
    const double n=1./std::sqrt(q.x*q.x+q.y*q.y+q.z*q.z+q.w*q.w);
    q.x*=n;q.y*=n;q.z*=n;q.w*=n;return q;
}
// A body part's movement away from the pose the coat was cut in.
struct Pose
{
    Quat Q;V3 T;
    V3 At(const V3& p)const{return Q.Turn(p)+T;}
};
// The same movement as a matrix, for the inner loops.
struct Move
{
    V3 R0,R1,R2,T;
    Move()=default;
    explicit Move(const Pose& P)
    {
        const V3 a=P.Q.Turn({1,0,0}),b=P.Q.Turn({0,1,0}),c=P.Q.Turn({0,0,1});
        R0={a.x,b.x,c.x};R1={a.y,b.y,c.y};R2={a.z,b.z,c.z};T=P.T;
    }
    V3 Turn(const V3& p)const{return {Dot(R0,p),Dot(R1,p),Dot(R2,p)};}
    V3 At(const V3& p)const{return Turn(p)+T;}
    V3 Back(const V3& p)const{const V3 d=p-T;return R0*d.x+R1*d.y+R2*d.z;}
};
struct Frame{V3 A,B,C;};   // orthonormal: across, down, outward
inline V3 Out(const Frame& F,const V3& v){return F.A*v.x+F.B*v.y+F.C*v.z;}
inline V3 In(const Frame& F,const V3& v){return {Dot(F.A,v),Dot(F.B,v),Dot(F.C,v)};}

struct Settings
{
    double Gravity=981.;
    double Mass=1.75;          // g per particle: lined waxed canvas, about 1.1 kg a square metre
    double Air=1.;             // scales real air drag
    double Stretch=2.e-7;      // compliance: larger is softer
    double Shear=4.e-6;
    double Bend=2.2e-5;
    double Hold=1.5e-5;        // pull toward the waist's own skin where Hold is under 1
    double Damp=9.;            // 1/s, relative movement between neighbours
    double Drag=.25;           // 1/s, movement against the wearer
    double Loft=40.;           // 1/s, against rising further once thrown well above where it hangs: a panel lifts the air over it too
    double Whirl=2.6;          // rad/s, fastest turn of the hips the cloth feels; what goes beyond carries it along
    double Lurch=900.;         // cm/s2, the same for a change of speed along the ground
    double Friction=.35;
    double Push=420.;          // cm/s, fastest a contact may move the cloth
    double Ease=1.0;           // cm the fit is loosened where the coat was cut touching the leg
    double Gap=1.5;            // cm between the middle of the cloth and the leg
    int StepsPerSecond=480;
};

class Cloth
{
public:
    static constexpr int MaxNodes=320,MaxLinks=640,MaxPairs=128,MaxLimbs=6,Bodies=6,MaxRopes=4,MaxTouch=20,MaxT=20,MaxA=32,MaxArms=4;
    enum EBody{Pelvis,Spine,ThighL,ThighR,ShinL,ShinR};
    Settings Set;
    int Count=0,Contacts=0;
    double Deepest=0.;         // cm, worst contact left after the last frame
    V3 X[MaxNodes];

    // The cage is measured from the coat, so it travels with the asset, not the code.
    bool Load(const char* Text)
    {
        const char* p=Text;Count=0;NArm=0;
        auto Num=[&p](){char* e=nullptr;const double v=std::strtod(p,&e);if(e==p){p=nullptr;return 0.;}p=e;return v;};
        if(!p||std::strncmp(p,"OAKUMCOAT 2",11))return false;
        p+=11;
        int n[7];for(int& v:n){v=int(Num());if(!p||v<0)return false;}
        if(n[0]<4||n[0]>MaxNodes||n[1]>MaxLinks||n[2]>MaxLinks||n[3]>MaxLinks||n[4]>MaxPairs||n[5]>MaxPairs||n[6]>MaxLimbs)return false;
        for(int i=0;i<n[0];++i)
        {
            double v[14];for(double& d:v){d=Num();if(!p)return false;}
            Rest[i]={v[0],v[1],v[2]};Hold[i]=v[3];
            for(int k=0;k<Bodies;++k)Skin[i][k]=v[4+k];
            for(int k=0;k<4;++k){Near[i][k]=int(v[10+k]);if(Near[i][k]<0||Near[i][k]>=n[0])return false;}
        }
        auto Ints=[&](int* To,int Total){for(int i=0;i<Total;++i){To[i]=int(Num());if(!p||To[i]<0||To[i]>=n[0])return false;}return true;};
        if(!Ints(&Str[0][0],n[1]*2)||!Ints(&Shr[0][0],n[2]*2)||!Ints(&Bnd[0][0],n[3]*3)||!Ints(&Ord[0][0],n[4]*2)||!Ints(&Edg[0][0],n[5]*2))return false;
        Rows=int(Num());Ring=int(Num());if(!p||Rows<2||Rows>MaxT||Ring<4||Ring>MaxA)return false;
        for(int l=0;l<n[6];++l)
        {
            auto& L=Limb[l];L.Far=0.;L.Body=int(Num());if(!p||L.Body<0||L.Body>=Bodies)return false;
            for(V3* v:{&L.O,&L.Ax,&L.Ux,&L.Uy}){v->x=Num();v->y=Num();v->z=Num();}
            L.Len=Num();L.T0=Num();L.T1=Num();
            for(int i=0;i<Rows;++i)for(int j=0;j<Ring;++j){L.R[i][j]=Num();if(L.R[i][j]>L.Far)L.Far=L.R[i][j];}
            if(!p||L.Len<1.||L.T1<=L.T0)return false;
        }
        int Total=n[0];NRope=int(Num());if(!p||NRope<0||NRope>MaxRopes)return false;
        for(int q=0;q<NRope;++q)
        {
            auto& Q=Rope[q];Q.First=Total;Q.Count=int(Num());Q.Thick=Num();Q.Weight=Num();
            if(!p||Q.Count<4||Total+Q.Count>MaxNodes)return false;
            for(int i=0;i<Q.Count;++i,++Total)
            {
                Rest[Total].x=Num();Rest[Total].y=Num();Rest[Total].z=Num();
                Beside[Total]=int(Num());Axis[Total]=int(Num());
                if(!p||Beside[Total]<0||Beside[Total]>=n[0]||Axis[Total]<0||Axis[Total]>2)return false;
            }
        }
        NStr=n[1];NShr=n[2];NBnd=n[3];NOrd=n[4];NEdg=n[5];NLimb=n[6];Count=n[0];
        for(int i=0;i<Count;++i)X[i]=Rest[i];
        for(int i=0;i<Count;++i){Frames(X,i,Zero[i]);Inv[i]=Hold[i]>=.999?0.:1./Set.Mass;}
        // Ropes hang from the coat and rest on it; they are too light to pull it back.
        for(int q=0;q<NRope;++q)
        {
            const auto& Q=Rope[q];
            for(int k=0;k<Q.Count;++k)X[Q.First+k]=Rest[Q.First+k];   // all of them first: a frame looks at both neighbours
            for(int k=0;k<Q.Count;++k)
            {
                const int i=Q.First+k;Zero[i]=Along(X,Zero[Beside[i]],i,Q);
                Inv[i]=k==0||k==Q.Count-1?0.:1./Q.Weight;NTouch[i]=0;
                for(int c=0;c<Count&&NTouch[i]<MaxTouch;++c)if(Len(Rest[c]-Rest[i])<9.)Touch[i][NTouch[i]++]=c;
            }
        }
        for(int k=0;k<NStr;++k)LStr[k]=Len(Rest[Str[k][1]]-Rest[Str[k][0]]);
        for(int k=0;k<NShr;++k)LShr[k]=Len(Rest[Shr[k][1]]-Rest[Shr[k][0]]);
        for(int k=0;k<NBnd;++k)
        {
            const int i=Bnd[k][0],j=Bnd[k][1],m=Bnd[k][2];
            CBnd[k]=In(Zero[j],Rest[j]-(Rest[i]+Rest[m])*.5);
        }
        for(int k=0;k<NOrd;++k)GOrd[k]=Least(Dot(Zero[Ord[k][0]].C,Rest[Ord[k][1]]-Rest[Ord[k][0]]),1.6);
        // Where the coat already lies closer than the gap, that is its fit.
        for(int i=0;i<Count;++i)for(int l=0;l<NLimb;++l)
        {
            V3 N;const double d=Depth(Limb[l],Rest[i],0.,N);
            Clear[i][l]=d<-99.?Set.Gap:Least(Set.Gap,-d+Set.Ease);
        }
        Ready=false;return true;
    }
    int Bones()const{return NRope?Rope[NRope-1].First+Rope[NRope-1].Count:Count;}   // cloth first, then ropes
    void Reset(const Pose* Now)
    {
        for(int b=0;b<Bodies;++b)Last[b]=Now[b];
        for(int i=0;i<Count;++i){X[i]=Skinned(Now,i);V[i]=V3();}
        for(int i=0;i<Count;++i)Frames(X,i,Now_[i]);
        for(int q=0;q<NRope;++q)for(int k=0;k<Rope[q].Count;++k)
        {
            const int i=Rope[q].First+k;X[i]=Riding(i);V[i]=V3();
        }
        Gone=V3();Ready=true;Contacts=0;Deepest=0.;
    }
    // Hands and forearms that may brush the coat, as capsules in world space. Call before each Advance. End, if given, is the radius at B.
    void Arms(int n,const V3* A,const V3* B,const double* Radius,const double* End=nullptr)
    {
        n=n<0?0:n>MaxArms?int(MaxArms):n;
        const bool Same=n==NArm;NArm=n;
        for(int k=0;k<n;++k){ArmA0[k]=Same?ArmA1[k]:A[k];ArmB0[k]=Same?ArmB1[k]:B[k];ArmA1[k]=A[k];ArmB1[k]=B[k];ArmR[k]=Radius[k];ArmS[k]=(End?End[k]:Radius[k])-Radius[k];}
    }
    // Wind is the air's own velocity. A long hitch is cut short, never blown up.
    void Advance(const Pose* Now,double Dt,const V3& Wind)
    {
        if(!Count)return;
        if(!Ready||!(Dt>0.)){Reset(Now);return;}
        // A door, a ferry or a loaded save moves the wearer at once; the coat comes along.
        const V3 Jump=Now[Pelvis].At(Rest[0])-Last[Pelvis].At(Rest[0]);
        if(Len(Jump)>(Dt*1500.>65.?Dt*1500.:65.)){Reset(Now);return;}
        const double Span=Dt<.1?Dt:.1;
        int Steps=int(std::ceil(Span*Set.StepsPerSecond-1.e-6));if(Steps<1)Steps=1;
        const double h=Span/Steps;Contacts=0;Deepest=0.;
        Move Prev[Bodies],Mid[Bodies];
        for(int b=0;b<Bodies;++b)Mid[b]=Move(Last[b]);
        // He can face about in a tenth of a second. Felt in full, that would throw the hem out level.
        const Quat &A=Last[Pelvis].Q,&B=Now[Pelvis].Q;
        const double tz=B.w*-A.z+B.z*A.w+B.y*A.x-B.x*A.y,tw=B.w*A.w+B.x*A.x+B.y*A.y+B.z*A.z;
        double Spin=2.*std::atan2(tw<0.?-tz:tz,std::fabs(tw));const double Felt=Set.Whirl*Dt;
        Spin=Spin>Felt?Spin-Felt:Spin<-Felt?Spin+Felt:0.;
        const double sn=std::sin(Spin/Steps),cs=std::cos(Spin/Steps);const V3 Mark(0,0,Rest[0].z);
        // The same for a sudden change of course: only so much of it reaches the cloth.
        V3 Go=(Now[Pelvis].At(Mark)-Last[Pelvis].At(Mark))*(1./Dt),Kick=Go-Gone;Kick.z=0.;Gone=Go;
        const double Sharp=Len(Kick);Kick=Sharp>Set.Lurch*Dt?Kick*((1.-Set.Lurch*Dt/Sharp)/Steps):V3();
        for(int s=1;s<=Steps;++s)
        {
            const double t=double(s)/Steps;
            for(int b=0;b<Bodies;++b)
            {
                Prev[b]=Mid[b];Pose P;
                P.Q=Blend(Last[b].Q,Now[b].Q,t);P.T=Last[b].T+(Now[b].T-Last[b].T)*t;Mid[b]=Move(P);
            }
            for(int k=0;k<NArm;++k){ArmA[k]=ArmA0[k]+(ArmA1[k]-ArmA0[k])*t;ArmB[k]=ArmB0[k]+(ArmB1[k]-ArmB0[k])*t;}
            if(Kick.x!=0.||Kick.y!=0.)for(int i=0;i<Count;++i)V[i]+=Kick;
            if(Spin!=0.)
            {
                const V3 O=Prev[Pelvis].At(Mark);
                for(int i=0;i<Count;++i)
                {
                    const V3 d=X[i]-O,v=V[i]-Go;
                    X[i]=O+V3(d.x*cs-d.y*sn,d.x*sn+d.y*cs,d.z);V[i]=Go+V3(v.x*cs-v.y*sn,v.x*sn+v.y*cs,v.z);
                }
            }
            Step(Prev,Mid,h,Wind,s==Steps);
        }
        for(int b=0;b<Bodies;++b)Last[b]=Now[b];
    }
    // Turn of a particle's neighbourhood away from the cut pose, columns A,B,C.
    void Turned(int i,double M[3][3])const
    {
        Frame F;
        if(i<Count)Frames(X,i,F);
        else{Frame B;Frames(X,Beside[i],B);int q=0;while(i>=Rope[q].First+Rope[q].Count)++q;F=Along(X,B,i,Rope[q]);}
        const Frame& Z=Zero[i];
        const double f[3][3]={{F.A.x,F.B.x,F.C.x},{F.A.y,F.B.y,F.C.y},{F.A.z,F.B.z,F.C.z}};
        const double z[3][3]={{Z.A.x,Z.B.x,Z.C.x},{Z.A.y,Z.B.y,Z.C.y},{Z.A.z,Z.B.z,Z.C.z}};
        for(int r=0;r<3;++r)for(int c=0;c<3;++c)M[r][c]=f[r][0]*z[c][0]+f[r][1]*z[c][1]+f[r][2]*z[c][2];
    }
    const V3& RestAt(int i)const{return Rest[i];}
    void Shift(const V3& By){for(int i=0;i<Bones();++i)X[i]+=By;for(auto& B:Last)B.T+=By;for(int k=0;k<NArm;++k){ArmA1[k]+=By;ArmB1[k]+=By;}}   // moving street origin

private:
    struct FLimb{int Body=0;V3 O,Ax,Ux,Uy;double Len=1,T0=0,T1=1,Far=0,R[MaxT][MaxA];};
    V3 Rest[MaxNodes],V[MaxNodes],Old[MaxNodes],CBnd[MaxLinks];
    Frame Zero[MaxNodes],Now_[MaxNodes];
    double Hold[MaxNodes],Skin[MaxNodes][Bodies],Inv[MaxNodes],LStr[MaxLinks],LShr[MaxLinks],GOrd[MaxPairs],Clear[MaxNodes][MaxLimbs];
    int Near[MaxNodes][4],Str[MaxLinks][2],Shr[MaxLinks][2],Bnd[MaxLinks][3],Ord[MaxPairs][2],Edg[MaxPairs][2];
    FLimb Limb[MaxLimbs];
    struct FRope{int First=0,Count=0;double Thick=1,Weight=4;};
    FRope Rope[MaxRopes];
    int NRope=0,Beside[MaxNodes]={},Axis[MaxNodes]={},NTouch[MaxNodes]={},Touch[MaxNodes][MaxTouch]={};
    Pose Last[Bodies];V3 Gone;   // and how fast the hips went over the ground
    int NArm=0;V3 ArmA0[MaxArms],ArmB0[MaxArms],ArmA1[MaxArms],ArmB1[MaxArms],ArmA[MaxArms],ArmB[MaxArms];double ArmR[MaxArms]={},ArmS[MaxArms]={};
    int NStr=0,NShr=0,NBnd=0,NOrd=0,NEdg=0,NLimb=0,Rows=0,Ring=0;
    bool Ready=false;

    static double Least(double a,double b){return a<b?a:b;}
    void Frames(const V3* P,int i,Frame& F)const
    {
        const V3 a=P[Near[i][1]]-P[Near[i][0]],b=P[Near[i][3]]-P[Near[i][2]];
        F.B=Unit(b,V3(0,0,-1));
        F.C=Unit(Cross(F.B,a),V3(0,-1,0));
        F.A=Cross(F.C,F.B);
    }
    // A rope's own frame: its run, squared up to the cloth beside it.
    Frame Along(const V3* P,const Frame& Cloth_,int i,const FRope& Q)const
    {
        const int a=i>Q.First?i-1:i,b=i<Q.First+Q.Count-1?i+1:i;Frame F;
        F.B=Unit(P[b]-P[a],V3(0,0,-1));
        const V3 To=Axis[i]==0?Cloth_.A:Axis[i]==1?Cloth_.B:Cloth_.C;
        F.C=Unit(To-F.B*Dot(To,F.B),Cloth_.C);F.A=Cross(F.C,F.B);return F;
    }
    // Where a point sewn to the cloth beside it has gone.
    V3 Riding(int i)const
    {
        const int c=Beside[i];return X[c]+Out(Now_[c],In(Zero[c],Rest[i]-Rest[c]));
    }
    void Ropes(double h)
    {
        for(int i=0;i<Count;++i)Frames(X,i,Now_[i]);
        for(int q=0;q<NRope;++q)
        {
            const auto& Q=Rope[q];const int e=Q.First+Q.Count;
            for(int i=Q.First;i<e;++i)
            {
                Old[i]=X[i];if(Inv[i]<=0.){X[i]=Riding(i);continue;}
                // Air and the braid's own friction, measured against the coat it lies on.
                V[i]+=(V[Beside[i]]-V[i])*(1.-std::exp(-9.*h));
                V[i]+=V3(0,0,-Set.Gravity)*h;X[i]+=V[i]*h;
            }
            for(int Pass=0;Pass<3;++Pass)
            {
                for(int i=Q.First+1;i<e;++i)Pull(i-1,i,Len(Rest[i]-Rest[i-1]),0.);
                for(int i=Q.First+2;i<e;++i)Pull(i-2,i,Len(Rest[i]-Rest[i-2]),6.e-6/(h*h));
                for(int i=Q.First+1;i<e-1;++i)for(int t=0;t<NTouch[i];++t)
                {
                    const int c=Touch[i][t];const V3 d=X[i]-X[c];const double u=Dot(d,Now_[c].C);
                    const double Want=Least(Dot(Rest[i]-Rest[c],Zero[c].C),Q.Thick);
                    if(u<Want&&u>Want-4.&&Dot(d,d)-u*u<9.)X[i]+=Now_[c].C*Least(Want-u,60.*h);
                }
            }
            // A short lashed loop swings, it never whips over its own ring.
            for(int i=Q.First+1;i<e-1;++i)
            {
                const V3 At=Riding(i),d=X[i]-At;const double L=Len(d);
                X[i]-=d*(L>1.e-6?(L>5.?1.-5./L:0.)+4.*h:0.);
            }
            for(int i=Q.First;i<e;++i)
            {
                V[i]=(X[i]-Old[i])*(1./h);const double s=Len(V[i]-V[Beside[i]]);
                if(s>900.)V[i]=V[Beside[i]]+(V[i]-V[Beside[i]])*(900./s);
            }
        }
    }
    template<class TMove>V3 Skinned(const TMove* B,int i)const
    {
        V3 p;for(int k=0;k<Bodies;++k)if(Skin[i][k]>0.)p+=B[k].At(Rest[i])*Skin[i][k];
        return p;
    }
    // How far p (cut-pose space of the limb) is inside the measured profile.
    double Depth(const FLimb& L,const V3& p,double Gap,V3& N)const
    {
        const V3 d=p-L.O;const double s=Dot(d,L.Ax)/L.Len;
        if(s<L.T0-.05||s>L.T1+.05)return -1.e3;
        const V3 r=d-L.Ax*Dot(d,L.Ax);const double q=Len(r);
        if(q<1.e-6||q>L.Far+Gap)return -1.e3;
        double a=std::atan2(Dot(r,L.Uy),Dot(r,L.Ux))*Ring/(2.*3.14159265358979323846);if(a<0.)a+=Ring;
        int j=int(a);const double fa=a-j;j%=Ring;const int k=(j+1)%Ring;
        double t=(s-L.T0)/(L.T1-L.T0)*(Rows-1);t=t<0.?0.:t>Rows-1.0001?Rows-1.0001:t;
        const int i=int(t);const double ft=t-i;
        const double lo=L.R[i][j]*(1-fa)+L.R[i][k]*fa,hi=L.R[i+1][j]*(1-fa)+L.R[i+1][k]*fa;
        const double R=lo*(1-ft)+hi*ft;
        const V3 er=r*(1./q);
        const double Slope=(hi-lo)*(Rows-1)/((L.T1-L.T0)*L.Len);
        const double Round=((L.R[i][k]-L.R[i][j])*(1-ft)+(L.R[i+1][k]-L.R[i+1][j])*ft)*Ring/(2.*3.14159265358979323846*(R>1.?R:1.));
        const V3 g=er-L.Ax*Slope-Cross(L.Ax,er)*Round;
        const double n=Len(g);N=g*(1./n);
        return (R+Gap-q)/n;
    }
    void Pull(int a,int b,double Want,double Alpha)
    {
        const double w=Inv[a]+Inv[b];if(w<=0.)return;
        const V3 d=X[b]-X[a];const double L=Len(d);if(L<1.e-6)return;
        const V3 m=d*((Want-L)/((w+Alpha)*L));
        X[a]-=m*Inv[a];X[b]+=m*Inv[b];
    }
    void Step(const Move* From,const Move* To,double h,const V3& Wind,bool Final)
    {
        const double h2=1./(h*h),Ease=std::exp(-Set.Drag*h);
        for(int i=0;i<Count;++i)
        {
            Old[i]=X[i];
            if(Inv[i]<=0.){X[i]=Skinned(To,i);continue;}
            Frames(X,i,Now_[i]);
            // Drag of a 16 square centimetre patch in air at 1.2 kg a cubic metre.
            const V3 Rel=Wind-V[i];const double vn=Dot(Rel,Now_[i].C);
            const double F=.5*1.2e-3*1.2*16.*Set.Air*std::fabs(vn)*vn;
            const V3 Carry=(To[Pelvis].At(Rest[i])-From[Pelvis].At(Rest[i]))*(1./h);
            V3 Own=(V[i]-Carry)*Ease;
            // A running thigh kicks the tail with 5 m/s. Left to itself it would sail up to his elbow.
            const double High=(X[i].z-To[Pelvis].At(Rest[i]).z-6.)*(1./16.);
            if(High>0.&&Own.z>0.)Own.z*=std::exp(-Set.Loft*(High<1.?High:1.)*h);
            V[i]=Carry+Own;
            V[i]+=(Now_[i].C*(F*Inv[i])+V3(0,0,-Set.Gravity))*h;
            X[i]+=V[i]*h;
        }
        for(int k=0;k<NStr;++k)Pull(Str[k][0],Str[k][1],LStr[k],Set.Stretch*h2);
        for(int k=0;k<NShr;++k)Pull(Shr[k][0],Shr[k][1],LShr[k],Set.Shear*h2);
        for(int k=0;k<NBnd;++k)
        {
            const int i=Bnd[k][0],j=Bnd[k][1],m=Bnd[k][2];
            const double w=Inv[j]+.25*(Inv[i]+Inv[m]);if(w<=0.)continue;
            const V3 e=Out(Now_[j],CBnd[k])-(X[j]-(X[i]+X[m])*.5);
            const V3 l=e*(1./(w+Set.Bend*h2));
            X[j]+=l*Inv[j];X[i]-=l*(.5*Inv[i]);X[m]-=l*(.5*Inv[m]);
        }
        for(int i=0;i<Count;++i)if(Inv[i]>0.&&Hold[i]>0.)
            X[i]+=(Skinned(To,i)-X[i])*(Inv[i]/(Inv[i]+Set.Hold*h2/Hold[i]));
        for(int k=0;k<NOrd;++k)
        {
            const int a=Ord[k][0],b=Ord[k][1];const double w=Inv[a]+Inv[b];if(w<=0.)continue;
            const V3 d=X[b]-X[a];const double u=Dot(Now_[a].C,d);double g=u-GOrd[k];
            // Only where the flap still lies over this part of the side panel.
            if(g>=0.||g<-5.||Dot(d,d)-u*u>20.)continue;
            g=-Least(-g,40.*h);
            const V3 m=Now_[a].C*(g/w);X[b]-=m*Inv[b];X[a]+=m*Inv[a];
        }
        // A passing hand presses the coat aside, and the leg behind has the last word.
        for(int k=0;k<NArm;++k)
        {
            const V3 e=ArmB[k]-ArmA[k];const double ee=Dot(e,e);
            for(int i=0;i<Count;++i)if(Inv[i]>0.)
            {
                double t=ee>1.e-9?Dot(X[i]-ArmA[k],e)/ee:0.;t=t<0.?0.:t>1.?1.:t;const double R=ArmR[k]+ArmS[k]*t;
                const V3 d=X[i]-(ArmA[k]+e*t);const double u=Dot(d,Now_[i].C),Side=Dot(d,d)-u*u;
                if(Side>=R*R)continue;
                // Beside the hand on whichever side it already is, so a raised flap can swing over an arm.
                const double g=std::sqrt(R*R-Side)-std::fabs(u);
                if(g>0.){X[i]+=Now_[i].C*((u<0.?-1.:1.)*Least(g,Set.Push*h));++Contacts;}
            }
        }
        for(int i=0;i<Count;++i)if(Inv[i]>0.)for(int l=0;l<NLimb;++l)
        {
            const auto& L=Limb[l];const Move& B=To[L.Body];V3 N;
            const V3 p=B.Back(X[i]);const double d=Depth(L,p,Clear[i][l],N);
            if(d<=0.||d>9.)continue;
            const V3 n=B.Turn(N);
            const double Give=Least(d,Set.Push*h);X[i]+=n*Give;++Contacts;
            // The cloth drags on moving trousers instead of sliding freely.
            const V3 Slip=(X[i]-Old[i])-(B.At(p)-From[L.Body].At(p));
            const V3 Side=Slip-n*Dot(Slip,n);const double s=Len(Side),Most=Set.Friction*d;
            if(s>1.e-9)X[i]-=Side*(s<Most?1.:Most/s);
        }
        for(int i=0;i<Count;++i)
        {
            V[i]=(X[i]-Old[i])*(1./h);
            const double s=Len(V[i]-(To[Pelvis].T-From[Pelvis].T)*(1./h));
            if(s>1500.)V[i]=V[i]*(1500./s);
        }
        const double c=1.-std::exp(-Set.Damp*h);
        for(int k=0;k<NStr;++k)Calm(Str[k][0],Str[k][1],c);
        for(int k=0;k<NBnd;++k)Calm(Bnd[k][0],Bnd[k][2],c);
        if(NRope)Ropes(h);
        if(Final)for(int i=0;i<Count;++i)for(int l=0;l<NLimb;++l)
        {
            V3 N;const double d=Depth(Limb[l],To[Limb[l].Body].Back(X[i]),Clear[i][l],N);
            if(Inv[i]>0.&&d>Deepest&&d<9.)Deepest=d;
        }
    }
    void Calm(int a,int b,double c)
    {
        const double w=Inv[a]+Inv[b];if(w<=0.)return;
        const V3 d=(V[b]-V[a])*(c/w);V[a]+=d*Inv[a];V[b]-=d*Inv[b];
    }
};
}
