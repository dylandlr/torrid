// Native numerical fixture for the live apron solver, with a minimal pelvis rig.
// This fixture never uses Unreal game code other than the real inl under test.
#include <string>
#include <algorithm>
#include <cmath>
#include <vector>
#include <cassert>
#include <cstdio>
using int32=int;
using std::sin;using std::cos;
#define TEXT(X) X
#define UE_DOUBLE_PI 3.141592653589793
#define INDEX_NONE -1
struct FVector {
 double x=0,y=0,z=0;
 static const FVector ZeroVector;
 FVector operator+(FVector p)const{return{x+p.x,y+p.y,z+p.z};}
 FVector operator-(FVector p)const{return{x-p.x,y-p.y,z-p.z};}
 FVector operator-()const{return{-x,-y,-z};}
 FVector operator*(double t)const{return{x*t,y*t,z*t};}
 FVector operator/(double t)const{return*this*(1/t);}
 friend FVector operator*(double t,FVector p){return p*t;}
 void operator/=(double t){*this=*this/t;}void operator+=(FVector p){*this=*this+p;}void operator-=(FVector p){*this=*this-p;}
 double operator|(FVector p)const{return x*p.x+y*p.y+z*p.z;}
 FVector operator^(FVector p)const{return {y*p.z-z*p.y,z*p.x-x*p.z,x*p.y-y*p.x};}
 double SizeSquared()const{return *this|*this;}
 double Size()const{return sqrt(SizeSquared());}
 bool IsNearlyZero()const{return Size()<1e-6;}
 FVector GetSafeNormal()const{return IsNearlyZero()?ZeroVector:*this/Size();}
 FVector GetClampedToMaxSize(double r)const{return Size()>r?GetSafeNormal()*r:*this;}
 static FVector VectorPlaneProject(FVector p,FVector n){return p-n*(p|n);}
};
const FVector FVector::ZeroVector{};
struct FQuat {
 static const FQuat Identity;
 FVector v;double w;
 FQuat():v(),w(1){}
 FQuat(FVector n,double a):v(n*sin(.5*a)),w(cos(.5*a)){}
 FQuat Inverse()const{auto q=*this;q.v=-v;return q;}
 FVector RotateVector(FVector p)const{return p+2.*(v^(w*p+(v^p)));}
 FVector UnrotateVector(FVector p)const{return Inverse().RotateVector(p);}
 FQuat operator*(FQuat q)const{FQuat a;a.w=w*q.w-(v|q.v);a.v=v*q.w+q.v*w+(v^q.v);return a;}
 FQuat GetNormalized()const{double d=sqrt(v.SizeSquared()+w*w);FQuat a;a.w=w/d;a.v=v/d;return a;}
 double GetAngle()const{return 2.*acos(std::clamp(w,-1.,1.));}
};
const FQuat FQuat::Identity{};
struct FTransform {
 FQuat r;FVector p;
 FTransform(FQuat q={},FVector x={}):r(q),p(x){}
 void AddToTranslation(FVector v){p+=v;} FVector GetTranslation()const{return p;}FQuat GetRotation()const{return r;}
 void SetRotation(FQuat q){r=q;}
 FVector TransformPosition(FVector a)const{return p+r.RotateVector(a);}
 FTransform operator*(FTransform b)const{return {b.r*r,b.TransformPosition(p)};}
};
struct FMath{
 template<class T>static T Clamp(T v,T l,T h){return std::clamp(v,l,h);}
 static double Sin(double v){return sin(v);}static double Cos(double v){return cos(v);}
 static double Pow(double v,double p){return pow(v,p);}static double Abs(double v){return fabs(v);}
 static double Exp(double v){return exp(v);}static int CeilToInt(double v){return int(ceil(v));}
 static bool IsFinite(double v){return std::isfinite(v);}static double Min(double x,double y){return std::min(x,y);}
 static double Max(double x,double y){return std::max(x,y);}
 static double RadiansToDegrees(double v){return v*180./UE_DOUBLE_PI;}
 static double FindDeltaAngleDegrees(double a,double b){return remainder(b-a,360.);}
 static FVector Lerp(FVector a,FVector b,double t){return a+(b-a)*t;}
};
struct FCommandLine{static int Get(){return 0;}};
struct FParse{static bool Value(int,const char*,double&){return false;}};
std::string Edition;
std::string PlayerEdition(){return Edition;}
struct FPose:std::vector<FTransform>{int Num()const{return int(size());}};
struct FReferenceSkeleton{
 std::vector<std::string> names={"root","pelvis","spine","flap_L","flap_R","thigh_L","thigh_R","shin_L","shin_R"};
 int GetParentIndex(int i)const{int parents[]={-1,0,1,1,1,1,1,5,6};return parents[i];}
 int FindBoneIndex(std::string k)const{return int(std::find(names.begin(),names.end(),k)-names.begin());}
 int GetNum()const{return 9;}
 FPose rest;
 FReferenceSkeleton(){for(auto p:std::vector<FVector>{{},{0,0,91},{0,0,12},{-15,8,7},{15,8,7},{-10,0,0},{10,0,0},{-1,2,-42},{1,2,-42}})rest.push_back({{},p});}
 const FPose& GetRefBonePose()const{return rest;}
 const FReferenceSkeleton& GetRefSkeleton()const{return *this;}
};
struct UPoseableMeshComponent{
 FReferenceSkeleton ref;
 FPose BoneSpaceTransforms=ref.rest;
 FQuat q;
 FQuat GetComponentQuat()const{return q;}
 FReferenceSkeleton* GetSkinnedAsset(){return &ref;}
};
struct ATidePawn{FVector RiggerOrigin;};
#include "../Source/Torrid/PlayerDrape.inl"

#include <fstream>
void check(int fps){
 std::ifstream src(Edition+"Drape.txt");assert(src);
 ATidePawn p;UPoseableMeshComponent legs;
 auto get=[&](FPose& v){
   for(auto& b:v)src>>b.p.x>>b.p.y>>b.p.z>>b.r.v.x>>b.r.v.y>>b.r.v.z>>b.r.w;
 };
 get(legs.ref.rest);
 std::vector<FPose> clips[3];
 for(auto& a:clips){int n=0;src>>n;assert(n>0);a.resize(n,legs.ref.rest);for(auto& v:a)get(v);}
 FPlayerDrape sim;
 const double dt=1./fps;
 double maxAngle=0,split=0,worst=0,settled=0,dist=0,rest=0;
 int hits=0;
 for(int i=0;i<fps*8;++i){
    const double t=i*dt;
    const double yaw=t<2?0:t<3?(t-2)*2.:2.;
    const double speed=t<.5?0:t<2?160:t<4?500:0;
    p.RiggerOrigin+=FVector{-sin(yaw),0,cos(yaw)}*speed*dt;
    legs.q=FQuat({0,1,0},yaw);
    auto& pose=legs.BoneSpaceTransforms;
    auto& a=clips[speed==0?0:speed<300?1:2];
    pose=a[int(t*60)%a.size()];
    sim.Solve(&p,&legs,dt,speed,yaw*180/UE_DOUBLE_PI,i==0);
    assert(std::isfinite(sim.Response)&&sim.Response<=10.601);
    if(t<.5)rest=std::max(rest,sim.Response);
    if(t>=7.)settled=std::max(settled,sim.Response);
    maxAngle=std::max(maxAngle,sim.Response);
    hits+=sim.Contacts;
    split=std::max(split,fabs(sim.Angle[0]-sim.Angle[1]));
    worst=std::max(worst,sim.Penetration);
    dist+=sim.Response*dt;
 }
 printf("%s %d FPS peak %.4f split %.4f rest %.6f settled %.6f contact projections %d residual %.3f integrated %.3f\n",Edition.c_str(),fps,maxAngle,split,rest,settled,hits,worst,dist);
 assert(maxAngle>.5&&maxAngle<=10.601&&split>.1&&hits>0);
 assert(rest<.45&&fabs(rest-settled)<.005&&worst<.011);
 p.RiggerOrigin.x+=200;
 sim.Solve(&p,&legs,dt,0.,0.,false);assert(sim.Response==0.&&sim.Substeps==0);
 sim.Solve(&p,&legs,.26,0.,0.,false);assert(sim.Response==0.&&sim.Substeps==0);
}
int main(){for(auto name:{"Brine","Marl"}){Edition=name;for(int fps:{24,30,60,90,120,180})check(fps);}}
