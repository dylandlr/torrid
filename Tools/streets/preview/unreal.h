// Just enough of Unreal to compile the game's own street drawing code off the machine that has Unreal.
// Used by draw_street.py. Nothing here ships.
#include <cfenv>
#include <limits>
#define UNSET_XY std::numeric_limits<double>::quiet_NaN()
#include "../shim.h"
#include <cstdarg>
#include <functional>
#include <set>
#define TEXT(x) x
#define UE_LOG(...) do{}while(0)
#define UE_PI 3.14159265358979323846
#define UE_TWO_PI 6.28318530717958647692
#define UE_ARRAY_COUNT(a) (sizeof(a)/sizeof(a[0]))
#define UE_BUILD_SHIPPING 1
#include <optional>
template<class T>using TOptional=std::optional<T>;
#define WITH_EDITOR 0
typedef char TCHAR; typedef uint8_t uint8; typedef int16_t int16; typedef uint64_t uint64;
#define ANSI_TO_TCHAR(x) (x)
#define ForceInit 0
struct Fm:FMath{
 template<class A,class B>static auto Min(A a,B b){typedef std::common_type_t<A,B> T;return T(a)<T(b)?T(a):T(b);}
 template<class A,class B>static auto Max(A a,B b){typedef std::common_type_t<A,B> T;return T(a)>T(b)?T(a):T(b);}
 template<class T>static T Abs(T a){return a<0?-a:a;}
 template<class T,class A,class B>static auto Clamp(T v,A a,B b){typedef std::common_type_t<T,A,B> R;return R(v)<R(a)?R(a):R(v)<R(b)?R(v):R(b);}
 static double Tan(double a){return std::tan(a);}static double Atan2(double a,double b){return std::atan2(a,b);}static double Acos(double a){return std::acos(a);}static double Asin(double a){return std::asin(a);}
 static double Pow(double a,double b){return std::pow(a,b);}static double Fmod(double a,double b){return std::fmod(a,b);}static double Exp(double a){return std::exp(a);}
 static double FloorToDouble(double a){return std::floor(a);}static int CeilToInt(double a){return(int)std::ceil(a);}static double Frac(double a){return a-std::floor(a);}
 static double Square(double a){return a*a;}static double Sign(double a){return a>0?1:a<0?-1:0;}
 static double DegreesToRadians(double a){return a*UE_PI/180;}static double RadiansToDegrees(double a){return a*180/UE_PI;}
 static double SmoothStep(double a,double b,double x){x=std::max(0.,std::min(1.,(x-a)/(b-a)));return x*x*(3-2*x);}
 template<class T>static T Lerp(T a,T b,double t){return T(a+(b-a)*t);}
};
#define FMath Fm
struct FVector{double X=0,Y=0,Z=0;FVector(){}explicit FVector(double a):X(a),Y(a),Z(a){}FVector(double x,double y,double z):X(x),Y(y),Z(z){}FVector(FVector2D a,double z):X(a.X),Y(a.Y),Z(z){}
 explicit operator FVector2D()const{return{X,Y};}
 FVector operator+(FVector o)const{return{X+o.X,Y+o.Y,Z+o.Z};}FVector operator-(FVector o)const{return{X-o.X,Y-o.Y,Z-o.Z};}FVector operator-()const{return{-X,-Y,-Z};}
 FVector operator*(double s)const{return{X*s,Y*s,Z*s};}FVector operator/(double s)const{return{X/s,Y/s,Z/s};}FVector operator*(FVector o)const{return{X*o.X,Y*o.Y,Z*o.Z};}
 FVector&operator+=(FVector o){X+=o.X;Y+=o.Y;Z+=o.Z;return*this;}FVector&operator*=(double s){X*=s;Y*=s;Z*=s;return*this;}
 FVector operator^(FVector o)const{return CrossProduct(*this,o);}double operator|(FVector o)const{return X*o.X+Y*o.Y+Z*o.Z;}bool operator==(FVector o)const{return X==o.X&&Y==o.Y&&Z==o.Z;}
 int Rotation()const{return 0;}
 double SizeSquared()const{return X*X+Y*Y+Z*Z;}double Size()const{return std::sqrt(SizeSquared());}double Length()const{return Size();}
 bool IsNearlyZero()const{return std::fabs(X)<1e-4&&std::fabs(Y)<1e-4&&std::fabs(Z)<1e-4;}
 FVector GetSafeNormal(double t=1e-8)const{double s=SizeSquared();if(s<t)return{};s=1/std::sqrt(s);return{X*s,Y*s,Z*s};}
 static FVector CrossProduct(FVector a,FVector b){return{a.Y*b.Z-a.Z*b.Y,a.Z*b.X-a.X*b.Z,a.X*b.Y-a.Y*b.X};}
 static const FVector UpVector,ForwardVector,RightVector,ZeroVector;};
const FVector FVector::UpVector(0,0,1),FVector::ForwardVector(1,0,0),FVector::RightVector(0,1,0),FVector::ZeroVector(0,0,0);
inline FVector operator*(double s,FVector v){return v*s;}
inline double operator|(FVector2D a,FVector2D b){return a.X*b.X+a.Y*b.Y;}
struct FString{std::string s;FString(){}FString(const char*c):s(c){}FString(std::string c):s(c){}const char*operator*()const{return s.c_str();}int Len()const{return(int)s.size();}
 FString ToUpper()const{std::string t=s;for(char&c:t)c=toupper(c);return t;}FString Left(int n)const{return s.substr(0,std::max(0,n));}FString Mid(int n)const{return s.substr(std::min<size_t>(n,s.size()));}
 int Find(const char*t,int=0,int=0,int from=0)const{auto p=s.find(t,std::max(0,from));return p==std::string::npos?-1:(int)p;}
 bool operator==(const char*c)const{return s==c;}bool IsEmpty()const{return s.empty();}
 FString operator+(const FString&o)const{return s+o.s;}FString&operator+=(const FString&o){s+=o.s;return*this;}
 auto begin()const{return s.begin();}auto end()const{return s.end();}
 static FString Printf(const char*f,...){char b[4096];va_list a;va_start(a,f);vsnprintf(b,4096,f,a);va_end(a);return b;}static FString FromInt(int n){return std::to_string(n);}};
namespace ESearchCase{enum{CaseSensitive,IgnoreCase};}namespace ESearchDir{enum{FromStart,FromEnd};}
struct FBox2D{V Min,Max;FBox2D(int){}FBox2D(V a,V b):Min(a),Max(b){}};
struct FColor{uint8 R=0,G=0,B=0,A=255;FColor(){}FColor(int r,int g,int b):R(r),G(g),B(b){}};
struct FCommandLine{static std::set<std::string>&On(){static std::set<std::string>s;return s;}static const char*Get(){return"";}};
struct FParse{static bool Param(const char*,const char*p){return FCommandLine::On().count(p)>0;}};
template<class A,class B>struct TPair{A Key;B Value;TPair(A a,B b):Key(a),Value(b){}};
struct FProcMeshTangent{FProcMeshTangent(FVector,bool){}};
struct FLinearColor{double R=0,G=0,B=0;FLinearColor(){}FLinearColor(double r,double g,double b):R(r),G(g),B(b){}
 static double In(int v){double c=v/255.;return c<=.04045?c/12.92:std::pow((c+.055)/1.055,2.4);}static FLinearColor FromSRGBColor(FColor c){return{In(c.R),In(c.G),In(c.B)};}
 FColor ToFColor(bool)const{auto q=[](double v){return(int)std::floor(std::max(0.,std::min(1.,v))*255.999);};return{q(R),q(G),q(B)};}
 FLinearColor operator*(double s)const{return{R*s,G*s,B*s};}FLinearColor operator*(FLinearColor o)const{return{R*o.R,G*o.G,B*o.B};}FLinearColor operator+(FLinearColor o)const{return{R+o.R,G+o.G,B+o.B};}FLinearColor operator-(FLinearColor o)const{return{R-o.R,G-o.G,B-o.B};}};
struct FTransform{FVector At;FTransform(){}FTransform(int,FVector a):At(a){}FVector GetLocation()const{return At;}};
struct FCarillon{FTransform Pivot;int Head=0;};
