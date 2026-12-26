// Draws one flat wall through Tools/VeyRelief.ush without Unreal: the shader's own text is compiled here as C++.
//   g++ -O2 -std=c++17 -I Tools relief.cpp && ./a.out height.raw size metres depth_cm yaw distance_m floor(0/1) out.ppm
// height.raw is size*size bytes of B,G,R,A. The upper picture is the colour alone, the lower one has the depth and its light. It also walks
// the real pits in space with fine steps and prints how far the shader lands from them.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <vector>
struct float2{float x,y;float2(float a=0,float b=0):x(a),y(b){}};struct float3{float x,y,z;float3(float a=0,float b=0,float c=0):x(a),y(b),z(c){}};struct float4{float x,y,z,a;};
float2 operator+(float2 a,float2 b){return{a.x+b.x,a.y+b.y};}float2 operator*(float2 a,float b){return{a.x*b,a.y*b};}
float3 operator+(float3 a,float3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}float3 operator-(float3 a,float3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}float3 operator-(float3 a){return{-a.x,-a.y,-a.z};}float3 operator*(float3 a,float b){return{a.x*b,a.y*b,a.z*b};}
float dot(float3 a,float3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}float3 cross(float3 a,float3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float length(float3 a){return std::sqrt(dot(a,a));}float3 normalize(float3 a){return a*(1/length(a));}
float saturate(float a){return std::min(1.f,std::max(0.f,a));}float lerp(float a,float b,float t){return a+(b-a)*t;}float max(float a,float b){return std::max(a,b);}float min(float a,float b){return std::min(a,b);}
using std::floor;using std::abs;
struct Tex{int n;std::vector<unsigned char>d;float4 at(float2 u)const{float x=(u.x-std::floor(u.x))*n-.5f,y=(u.y-std::floor(u.y))*n-.5f;int i=(int)std::floor(x),j=(int)std::floor(y);float fx=x-i,fy=y-j;float o[4]={};
 for(int a=0;a<2;a++)for(int b=0;b<2;b++){const unsigned char*p=&d[4*(((j+b+n)%n)*n+(i+a+n)%n)];float w=(a?fx:1-fx)*(b?fy:1-fy)/255;for(int c=0;c<4;c++)o[c]+=w*p[c];}return{o[2],o[1],o[0],o[3]};}};
#define Texture2DSampleGrad(T,S,U,X,Y) T.at(U)
#define BRANCH
#define LOOP
struct Pair{float2 u[3];float3 p[3];};
static float2 DX(const Pair&q,float2){return{q.u[1].x-q.u[0].x,q.u[1].y-q.u[0].y};}static float2 DY(const Pair&q,float2){return{q.u[2].x-q.u[0].x,q.u[2].y-q.u[0].y};}static float3 DX(const Pair&q,float3){return q.p[1]-q.p[0];}static float3 DY(const Pair&q,float3){return q.p[2]-q.p[0];}
#define ddx(v) DX(Q,v)
#define ddy(v) DY(Q,v)
float2 Sink(const Pair&Q,float2 UV,float3 Rel,float3 Face,const Tex&High,float Depth){
#include "VeyRelief.ush"
}
int main(int c,char**v){
 if(c<9)return 1;Tex T;T.n=atoi(v[2]);T.d.resize(4*T.n*T.n);FILE*f=fopen(v[1],"rb");if(!f||fread(T.d.data(),1,T.d.size(),f)!=T.d.size())return 2;fclose(f);
 float metres=atof(v[3]),deep=atof(v[4]),yaw=atof(v[5])*.0174533f,away=atof(v[6])*100;bool ground=atoi(v[7]);const int W=1200,H=560;
 // The wall is the plane y=0 looking at -y, or the ground z=0. The camera stands off it, turned along it by yaw.
 float3 N=ground?float3(0,0,1):float3(0,-1,0),cam=ground?float3(0,0,165):float3(0,-away,165);
 float pitch=ground?-yaw:0;float3 fwd=ground?float3(0,std::cos(pitch),std::sin(pitch)):float3(std::sin(yaw),std::cos(yaw),0),right=normalize(cross(fwd,float3(0,0,1))),up=cross(right,fwd);
 auto ray=[&](float x,float y,float3&p,float2&u){float3 d=fwd+right*((x-W*.5f)/W*1.5f)+up*((H*.5f-y)/W*1.5f);float t=-dot(cam,N)/dot(d,N);p=d*t;float3 w=cam+p;u=ground?float2(w.x/100/metres,-w.y/100/metres):float2(w.x/100/metres,-w.z/100/metres);return t>0;};
 std::vector<unsigned char>o(W*H*6,40);float most=0;std::vector<float>miss;
 for(int low=0;low<2;low++)for(int y=0;y<H;y++)for(int x=0;x<W;x++){Pair Q;if(!ray(x,y,Q.p[0],Q.u[0])||!ray(x+1,y,Q.p[1],Q.u[1])||!ray(x,y+1,Q.p[2],Q.u[2]))continue;
  float2 at=!low?Q.u[0]:Sink(Q,Q.u[0],Q.p[0],N,T,deep);most=max(most,std::hypot(at.x-Q.u[0].x,at.y-Q.u[0].y)*metres*100);
  if(low && x%9==0 && y%9==0 && length(Q.p[0])<1200 && dot(N,normalize(-Q.p[0]))>.2f){float3 d=normalize(Q.p[0]);float s=0,sink=-dot(d,N);float2 u=Q.u[0];for(int k=0;k<4000;k++){s=k*deep/4000;float3 w=cam+Q.p[0]+d*(s/sink);u=ground?float2(w.x/100/metres,-w.y/100/metres):float2(w.x/100/metres,-w.z/100/metres);if(s>=deep*(1-T.at(u).a))break;}miss.push_back(std::hypot(u.x-at.x,u.y-at.y)*metres*100);}
  float e=1.f/T.n,hx=T.at({at.x+e,at.y}).a-T.at({at.x-e,at.y}).a,hy=T.at({at.x,at.y+e}).a-T.at({at.x,at.y-e}).a,k=deep/(2*e*metres*100);float3 n=low?normalize(float3(-hx*k,hy*k,1)):float3(0,0,1),l=normalize(float3(-.35f,.75f,.56f));float s=.25f+.95f*saturate(dot(n,l));float4 q=T.at(at);
  for(int i=0;i<3;i++)o[3*((y+low*H)*W+x)+i]=(unsigned char)(255*saturate((i==0?q.x:i==1?q.y:q.z)*s));}
 f=fopen(v[8],"wb");fprintf(f,"P6 %d %d 255\n",W,H*2);fwrite(o.data(),1,o.size(),f);fclose(f);std::sort(miss.begin(),miss.end());printf("largest shift %.2f cm; against the real pits %.3f cm off in the middle, %.3f cm at 95 of 100\n",most,miss[miss.size()/2],miss[miss.size()*95/100]);
}
