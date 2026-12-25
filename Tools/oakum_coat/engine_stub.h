// Just enough of the engine's math, with its conventions, to run PlayerCoat.inl outside it.
#include <cmath>
#include <chrono>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <type_traits>
#include <cstdarg>
using int32=int;struct FString{std::string s;FString()=default;FString(const char*c):s(c){}FString(std::string c):s(c){}bool StartsWith(const char*p)const{return s.rfind(p,0)==0;}FString Mid(int n)const{return s.substr(n);}const char* operator*()const{return s.c_str();}FString operator+(const char*o)const{return s+o;}friend FString operator/(FString a,const char*b){return a.s+"/"+b;}};
#define TEXT(x) x
using TCHAR=char;
#define TCHAR_TO_ANSI(x) (x)
#define UE_LOG(a,b,...) printf(__VA_ARGS__),puts("")
constexpr int INDEX_NONE=-1;
struct FName{std::string s;FName(const char*c):s(c){}FName(std::string c):s(c){}FString ToString()const{return s;}};
struct FCString{static int Atoi(const char*c){return atoi(c);}};
struct FCommandLine{static const char*Get(){return "";}};struct FParse{static bool Param(const char*,const char*){return true;}};
struct FPaths{static FString ProjectPluginsDir(){return FString("P");}};
extern std::string CAGE;struct FFileHelper{static bool LoadFileToString(FString&t,const char*){t.s=CAGE;return true;}};
struct FPackageName{static bool DoesPackageExist(const char*){return true;}};
struct FMath{static double Max(double A,double B){return A>B?A:B;}};
struct FPlatformTime{static double Seconds(){return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}};
struct FVector{double X=0,Y=0,Z=0;FVector()=default;FVector(double a,double b,double c):X(a),Y(b),Z(c){}FVector operator+(FVector o)const{return{X+o.X,Y+o.Y,Z+o.Z};}FVector operator-(FVector o)const{return{X-o.X,Y-o.Y,Z-o.Z};}FVector operator*(double s)const{return{X*s,Y*s,Z*s};}double Size()const{return std::sqrt(X*X+Y*Y+Z*Z);}};
struct FMatrix{FVector R[3];FMatrix(FVector a,FVector b,FVector c,FVector):R{a,b,c}{}};
struct FQuat{double X=0,Y=0,Z=0,W=1;FQuat()=default;FQuat(double a,double b,double c,double d):X(a),Y(b),Z(c),W(d){}
 explicit FQuat(const FMatrix&M){double m[3][3];for(int c=0;c<3;++c){m[0][c]=M.R[c].X;m[1][c]=M.R[c].Y;m[2][c]=M.R[c].Z;}double q[4]={1+m[0][0]-m[1][1]-m[2][2],1-m[0][0]+m[1][1]-m[2][2],1-m[0][0]-m[1][1]+m[2][2],1+m[0][0]+m[1][1]+m[2][2]};int k=0;for(int i=1;i<4;++i)if(q[i]>q[k])k=i;double r=.5/std::sqrt(q[k]),v=q[k]*r;
  if(k==0){X=v;Y=(m[0][1]+m[1][0])*r;Z=(m[0][2]+m[2][0])*r;W=(m[2][1]-m[1][2])*r;}else if(k==1){Y=v;X=(m[0][1]+m[1][0])*r;Z=(m[1][2]+m[2][1])*r;W=(m[0][2]-m[2][0])*r;}else if(k==2){Z=v;X=(m[0][2]+m[2][0])*r;Y=(m[1][2]+m[2][1])*r;W=(m[1][0]-m[0][1])*r;}else{W=v;X=(m[2][1]-m[1][2])*r;Y=(m[0][2]-m[2][0])*r;Z=(m[1][0]-m[0][1])*r;}}
 FQuat operator*(const FQuat&b)const{return{W*b.X+X*b.W+Y*b.Z-Z*b.Y,W*b.Y-X*b.Z+Y*b.W+Z*b.X,W*b.Z+X*b.Y-Y*b.X+Z*b.W,W*b.W-X*b.X-Y*b.Y-Z*b.Z};}
 FQuat Inverse()const{return{-X,-Y,-Z,W};}FQuat GetNormalized()const{double n=1/std::sqrt(X*X+Y*Y+Z*Z+W*W);return{X*n,Y*n,Z*n,W*n};}
 FVector RotateVector(FVector v)const{FQuat q=*this*FQuat(v.X,v.Y,v.Z,0)*Inverse();return{q.X,q.Y,q.Z};}};
struct FTransform{FQuat Q;FVector T;FTransform()=default;FTransform(FQuat q,FVector t):Q(q),T(t){}FQuat GetRotation()const{return Q;}FVector GetTranslation()const{return T;}FTransform operator*(const FTransform&B)const{return{B.Q*Q,B.Q.RotateVector(T)+B.T};}FTransform GetRelativeTransform(const FTransform&P)const{return{P.Q.Inverse()*Q,P.Q.Inverse().RotateVector(T-P.T)};}};
template<class T>struct TArray{std::vector<T>v;int Num()const{return int(v.size());}void SetNum(int n){v.resize(n);}void Init(T x,int n){v.assign(n,x);}T&operator[](int i){return v.at(i);}const T&operator[](int i)const{return v.at(i);}auto begin(){return v.begin();}auto end(){return v.end();}auto begin()const{return v.begin();}auto end()const{return v.end();}};
struct FReferenceSkeleton{std::vector<std::string>n;std::vector<int>p;TArray<FTransform>r;int GetNum()const{return int(n.size());}int GetParentIndex(int i)const{return p[i];}FName GetBoneName(int i)const{return n[i];}int FindBoneIndex(FName f)const{for(int i=0;i<GetNum();++i)if(n[i]==f.s)return i;return -1;}const TArray<FTransform>&GetRefBonePose()const{return r;}};
struct USkeletalMesh{FReferenceSkeleton S;const FReferenceSkeleton&GetRefSkeleton()const{return S;}};
struct UMaterialInterface{};extern USkeletalMesh*COAT;template<class T>T*LoadObject(void*,const char*){if constexpr(std::is_same_v<T,USkeletalMesh>)return COAT;else{static T Made;return &Made;}}
struct AActor{};struct ECollisionEnabled{enum{NoCollision};};
struct USkinnedMeshComponent{TArray<FName>GetMaterialSlotNames()const{return Slots;}int GetNumLODs()const{return 1;}void ShowMaterialSection(int I,int,bool Drawn,int){Hidden[I]=!Drawn;}void SetMaterial(int I,UMaterialInterface*M){Worn[I]=M;}std::map<int,bool>Hidden;std::map<int,UMaterialInterface*>Worn;TArray<FName>Slots;};
struct UPoseableMeshComponent:USkinnedMeshComponent{USkeletalMesh*M=nullptr;TArray<FTransform>BoneSpaceTransforms;FQuat Q;FQuat GetComponentQuat(){return Q;}USkeletalMesh*GetSkinnedAsset(){return M;}void SetSkinnedAssetAndUpdate(USkeletalMesh*m){M=m;BoneSpaceTransforms=m->S.r;}
 void SetupAttachment(void*){}void SetCollisionEnabled(int){}void SetGenerateOverlapEvents(bool){}void SetCanEverAffectNavigation(bool){}void SetBoundsScale(float){}void SetCastShadow(bool){}void RegisterComponent(){}void SetVisibility(bool){}void MarkRefreshTransformDirty(){}void RefreshBoneTransforms(){}void MarkRenderDynamicDataDirty(){}};
template<class T>T*NewObject(AActor*){return new T;}
template<class T>struct TWeakObjectPtr{T*Get()const{return p;}T*p=nullptr;TWeakObjectPtr&operator=(T*q){p=q;return*this;}bool IsValid()const{return p;}T*operator->()const{return p;}};
template<class T>struct TUniquePtr:std::unique_ptr<T>{using std::unique_ptr<T>::unique_ptr;TUniquePtr&operator=(std::unique_ptr<T>&&o){std::unique_ptr<T>::operator=(std::move(o));return*this;}void Reset(){this->reset();}};
template<class T>std::unique_ptr<T>MakeUnique(){return std::make_unique<T>();}
template<class T>struct TStrongObjectPtr{T*p=nullptr;T*Get()const{return p;}bool IsValid()const{return p;}void Reset(T*q=nullptr){p=q;}};
