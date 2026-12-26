// Just enough of the engine's math, with its conventions, to run PlayerCoat.inl outside it.
#include <cmath>
#include <chrono>
#include <map>
#include <memory>
#include <string>
#include <vector>
#include <type_traits>
#include <cstdarg>
#include <cstdio>
#include <cstdint>
#include <initializer_list>
using uint8=std::uint8_t;
using int32=int;struct FString{std::string s;FString()=default;FString(const char*c):s(c){}FString(std::string c):s(c){}bool StartsWith(const char*p)const{return s.rfind(p,0)==0;}FString Mid(int n)const{return s.substr(n);}const char* operator*()const{return s.c_str();}FString operator+(const char*o)const{return s+o;}FString operator+(FString o)const{return s+o.s;}bool operator==(const char*o)const{return s==o;}static FString Printf(const char*f,...){char b[256];va_list a;va_start(a,f);vsnprintf(b,sizeof b,f,a);va_end(a);return FString(b);}friend FString operator+(const char*a,FString b){return a+b.s;}friend FString operator/(FString a,const char*b){return a.s+"/"+b;}};
#define TEXT(x) x
using TCHAR=char;
#define TCHAR_TO_ANSI(x) (x)
#define UE_LOG(a,b,...) printf(__VA_ARGS__),puts("")
constexpr int INDEX_NONE=-1;
struct FName{std::string s;FName(const char*c):s(c){}FName(std::string c):s(c){}explicit FName(FString c):s(c.s){}bool operator<(const FName&o)const{return s<o.s;}FString ToString()const{return s;}};
struct FCString{static int Atoi(const char*c){return atoi(c);}};
struct FCommandLine{static const char*Get(){return "";}};struct FParse{static bool Param(const char*,const char*k){return std::string(k)!="OldOutfit";}};
inline bool OWNCAGE=false;inline std::string READ;   // whether the outfit brings a cage, and the cage last read
struct FPaths{static FString ProjectPluginsDir(){return FString("P");}static bool FileExists(const FString&){return OWNCAGE;}};
template<class T>struct TArray;extern std::string CAGE,FOLDS[2];struct FFileHelper{static bool LoadFileToArray(TArray<uint8>&t,const char*p);static bool LoadFileToString(FString&t,const char*p){READ=p;t.s=CAGE;return true;}};
struct FPackageName{static bool DoesPackageExist(const FString&){return true;}};
struct FMath{static double Max(double A,double B){return A>B?A:B;}static double Sqrt(double A){return std::sqrt(A);}static double RadiansToDegrees(double A){return A*57.29577951308232;}static double SmoothStep(double A,double B,double X){X=X<=A?0:X>=B?1:(X-A)/(B-A);return X*X*(3-2*X);}};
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
template<class T>struct TArray{std::vector<T>v;int Num()const{return int(v.size());}T*GetData(){return v.data();}void Add(T x){v.push_back(x);}template<class A>void Emplace(A&&a){v.emplace_back(a);}void SetNum(int n){v.resize(n);}void Init(T x,int n){v.assign(n,x);}T&operator[](int i){return v.at(i);}const T&operator[](int i)const{return v.at(i);}auto begin(){return v.begin();}auto end(){return v.end();}auto begin()const{return v.begin();}auto end()const{return v.end();}};
inline bool FFileHelper::LoadFileToArray(TArray<uint8>&t,const char*p){const auto&f=FOLDS[std::string(p).find("Trouser")!=std::string::npos];t.v.assign(f.begin(),f.end());return !f.empty();}
template<class T>struct TConstArrayView{const T*d;int n;template<int N>TConstArrayView(T(&a)[N]):d(a),n(N){}template<class F>bool ContainsByPredicate(F f)const{for(int i=0;i<n;++i)if(f(d[i]))return true;return false;}};
template<class K,class V>struct TPair{K Key;V Value;};template<class K,class V>struct TMap{std::vector<TPair<K,V>>v;void Add(K k,V x){v.push_back({k,x});}int Num()const{return int(v.size());}auto begin(){return v.begin();}auto end(){return v.end();}};
struct FReferenceSkeleton{std::vector<std::string>n;std::vector<int>p;TArray<FTransform>r;int GetNum()const{return int(n.size());}int GetParentIndex(int i)const{return p[i];}FName GetBoneName(int i)const{return n[i];}int FindBoneIndex(FName f)const{for(int i=0;i<GetNum();++i)if(n[i]==f.s)return i;return -1;}const TArray<FTransform>&GetRefBonePose()const{return r;}};
struct USkeletalMesh{FReferenceSkeleton S;std::string N;FString GetName()const{return N;}bool FindMorphTarget(FName)const{return true;}const FReferenceSkeleton&GetRefSkeleton()const{return S;}};
struct UMaterialInterface{};extern USkeletalMesh*COAT,*OUTFIT[2];template<class T>T*LoadObject(void*,const char*p){if constexpr(std::is_same_v<T,USkeletalMesh>){const std::string q(p);return q.find("/Outfit/")==std::string::npos||q.find("CoatSkirt")!=std::string::npos?COAT:OUTFIT[q.find("Trousers")!=std::string::npos];}else{static T Made;return &Made;}}
struct AActor{};struct ECollisionEnabled{enum{NoCollision};};
struct USkinnedMeshComponent{virtual ~USkinnedMeshComponent()=default;USkeletalMesh*M=nullptr;USkinnedMeshComponent*Parent=nullptr;TArray<USkinnedMeshComponent*>Children;bool Seen=false,Shadow=false;USkeletalMesh*GetSkinnedAsset()const{return M;}USkinnedMeshComponent*GetAttachParent()const{return Parent;}const TArray<USkinnedMeshComponent*>&GetAttachChildren()const{return Children;}void SetupAttachment(USkinnedMeshComponent*p){Parent=p;p->Children.Add(this);}void SetVisibility(bool b){Seen=b;}bool IsVisible()const{return Seen;}void SetCastShadow(bool b){Shadow=b;}void UpdateFollowerComponent(){}
 TArray<FName>GetMaterialSlotNames()const{return Slots;}int GetNumLODs()const{return 1;}void ShowMaterialSection(int I,int,bool Drawn,int){Hidden[I]=!Drawn;}void SetMaterial(int I,UMaterialInterface*M){Worn[I]=M;}std::map<int,bool>Hidden;std::map<int,UMaterialInterface*>Worn;TArray<FName>Slots;};
struct USkeletalMeshComponent:USkinnedMeshComponent{bool bUseAttachParentBound=false;TMap<FName,float>Shapes;float Data[8]={};void SetSkeletalMesh(USkeletalMesh*m){M=m;}void SetLeaderPoseComponent(USkinnedMeshComponent*){}void DestroyComponent(){}void SetCollisionEnabled(int){}void SetGenerateOverlapEvents(bool){}void SetCanEverAffectNavigation(bool){}void RegisterComponent(){}void MarkRenderDynamicDataDirty(){}void ApplyAnimationCurvesToComponent(void*,const TMap<FName,float>*m){Shapes=*m;}void SetCustomPrimitiveDataFloat(int i,float f){Data[i]=f;}};
template<class T>T*Cast(USkinnedMeshComponent*p){return dynamic_cast<T*>(p);}
struct UPoseableMeshComponent:USkinnedMeshComponent{TArray<FTransform>BoneSpaceTransforms;FQuat Q;FQuat GetComponentQuat(){return Q;}void SetSkinnedAssetAndUpdate(USkeletalMesh*m){M=m;BoneSpaceTransforms=m->S.r;}
 void SetCollisionEnabled(int){}void SetGenerateOverlapEvents(bool){}void SetCanEverAffectNavigation(bool){}void SetBoundsScale(float){}void RegisterComponent(){}void MarkRefreshTransformDirty(){}void RefreshBoneTransforms(){}void MarkRenderDynamicDataDirty(){}};
template<class T>T*NewObject(AActor*){return new T;}
template<class T>struct TWeakObjectPtr{T*Get()const{return p;}T*p=nullptr;TWeakObjectPtr&operator=(T*q){p=q;return*this;}bool IsValid()const{return p;}T*operator->()const{return p;}};
template<class T>struct TUniquePtr:std::unique_ptr<T>{using std::unique_ptr<T>::unique_ptr;TUniquePtr&operator=(std::unique_ptr<T>&&o){std::unique_ptr<T>::operator=(std::move(o));return*this;}void Reset(){this->reset();}};
template<class T>std::unique_ptr<T>MakeUnique(){return std::make_unique<T>();}
template<class T>struct TStrongObjectPtr{T*p=nullptr;TStrongObjectPtr(T*q=nullptr):p(q){}T*Get()const{return p;}bool IsValid()const{return p;}void Reset(T*q=nullptr){p=q;}};
