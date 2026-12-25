// Just enough of Unreal's maths to compile Borough.cpp's layout functions unchanged.
#include <vector>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <algorithm>
#include <initializer_list>
#include <map>
#include <memory>
#include <string>
#include <cstdlib>
typedef int32_t int32; typedef uint32_t uint32; typedef int64_t int64;
struct FMath{
 static double Sin(double a){return std::sin(a);} static double Cos(double a){return std::cos(a);}
 static double Abs(double a){return std::fabs(a);} static double Sqrt(double a){return std::sqrt(a);}
 static int FloorToInt(double a){return (int)std::floor(a);} static int RoundToInt(double a){return (int)std::floor(a+.5);}
 template<class T>static T Min(T a,T b){return a<b?a:b;} template<class T>static T Max(T a,T b){return a>b?a:b;}
 static double Clamp(double v,double a,double b){return v<a?a:v<b?v:b;}
};
// Unreal leaves a default vector unset. The preview makes it NaN and traps its first use.
#ifndef UNSET_XY
#define UNSET_XY 0
#endif
struct FVector2D{double X=UNSET_XY,Y=UNSET_XY;FVector2D(){}FVector2D(double x,double y):X(x),Y(y){}
 FVector2D operator+(FVector2D o)const{return{X+o.X,Y+o.Y};}FVector2D operator-(FVector2D o)const{return{X-o.X,Y-o.Y};}
 FVector2D operator*(double s)const{return{X*s,Y*s};}FVector2D operator/(double s)const{return{X/s,Y/s};}FVector2D operator-()const{return{-X,-Y};}
 FVector2D&operator-=(FVector2D o){X-=o.X;Y-=o.Y;return*this;}
 static const FVector2D ZeroVector;FVector2D&operator+=(FVector2D o){X+=o.X;Y+=o.Y;return*this;}
 double SizeSquared()const{return X*X+Y*Y;}double Size()const{return std::sqrt(X*X+Y*Y);}
 FVector2D GetSafeNormal()const{double s=X*X+Y*Y;if(s==1)return*this;if(s<1e-8)return{};s=1/std::sqrt(s);return{X*s,Y*s};}};
inline const FVector2D FVector2D::ZeroVector{0,0};
inline FVector2D operator*(double s,FVector2D v){return v*s;}
typedef FVector2D V;
template<class T>struct TArray{std::vector<T>a;TArray(){}TArray(std::initializer_list<T>l):a(l){}
 int Num()const{return(int)a.size();}T&Last(){return a.back();}void Sort(){std::sort(a.begin(),a.end());}template<class F>void Sort(F f){std::stable_sort(a.begin(),a.end(),f);}void SetNumZeroed(int n){a.assign(n,T());}int Add(const T&t){a.push_back(t);return Num()-1;}
 T&operator[](int i){return a[i];}const T&operator[](int i)const{return a[i];}void RemoveAt(int i){a.erase(a.begin()+i);}
 template<class...U>int Emplace(U&&...u){a.push_back(T(std::forward<U>(u)...));return Num()-1;}void Append(std::initializer_list<T>l){a.insert(a.end(),l);}void Append(const TArray&o){a.insert(a.end(),o.a.begin(),o.a.end());}
 T&AddDefaulted_GetRef(){a.emplace_back();return a.back();}bool IsEmpty()const{return a.empty();}void Reserve(int n){a.reserve(n);}void Reset(){a.clear();}
 typename std::vector<T>::iterator begin(){return a.begin();}typename std::vector<T>::iterator end(){return a.end();}
 typename std::vector<T>::const_iterator begin()const{return a.begin();}typename std::vector<T>::const_iterator end()const{return a.end();}};
template<class T>T&&MoveTemp(T&t){return std::move(t);}
struct FRandomStream{mutable int32 Seed;FRandomStream(int32 s):Seed(s){}
 float FRand()const{Seed=(int32)((uint32)Seed*196314165U+907633515U);uint32 b=0x3F800000U|((uint32)Seed>>9);float f;std::memcpy(&f,&b,4);return f-1.f;}
 float FRandRange(float a,float b)const{return a+(b-a)*FRand();}
 int RandRange(int a,int b)const{int r=b-a+1;return a+(r>0?(int)(FRand()*(float)r):0);}};
