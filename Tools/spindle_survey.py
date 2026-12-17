"""Compile the game's actual parcel and concession placement functions for a headless sweep.
Uses the Windows SDK and MSVC. Run at the repo root. No Unreal graphics context required.
"""
from pathlib import Path
import json,subprocess,shutil
import studio
R=studio.R
SRC=R/'Source/Torrid'
OUT=studio.S/'Spindle/Survey'
# Minimal vector and collection adapters. DressPitch and DewFan are replaced with empty drawing functions.
prefix=r'''
#include <cmath>
#include <algorithm>
#include <vector>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <string>
#include <set>
using uint32=uint32_t;
struct V {
    double X,Y;
    V(double x=0,double y=0):X(x),Y(y){}
    V operator+(V b)const{return {X+b.X,Y+b.Y};}
    V operator-(V b)const{return {X-b.X,Y-b.Y};}
    V operator*(double f)const{return {X*f,Y*f};}
    V operator/(double f)const{return {X/f,Y/f};}
    void operator-=(V b){X-=b.X;Y-=b.Y;}
    double Size()const{return std::sqrt(X*X+Y*Y);}
    bool IsNearlyZero()const{return std::abs(X)<1.e-4 && std::abs(Y)<1.e-4;}
    V GetSafeNormal()const{return Size()<1.e-8?V():*this/Size();}
    static const V ZeroVector;
};
const V V::ZeroVector{};
template<class T> struct TArray:std::vector<T> {
    using std::vector<T>::vector;
    void Add(T obj){this->push_back(obj);}
    int Num()const{return (int)this->size();}
    void RemoveAt(int i){this->erase(this->begin()+i);}
    T& Last(){return this->back();}
};
#define MoveTemp std::move
namespace FMath {
    template<class T>T Min(T a,T b){return std::min(a,b);}
    template<class T>T Max(T a,T b){return std::max(a,b);}
    double Abs(double x){return std::abs(x);}
    double Sin(double x){return std::sin(x);}
    double Cos(double x){return std::cos(x);}
    int FloorToInt(double x){return int(std::floor(x));}
}
using TCHAR=char;
#define TEXT(x) x
struct FString {
    std::string value;
    template<class... T>static FString Printf(const char* fmt,T... args){
        char name[256];
        int n=std::snprintf(name,sizeof name,fmt,args...);
        assert(n>0 && n<256);
        return {name};
    }
};
struct FParse {static bool Param(int,const char*){return false;}};
struct FCommandLine {static int Get(){return 0;}};
'''
adapters=r'''
struct FWalk {std::vector<V> Ends;void Emplace(V A,V B){Ends.push_back(A);Ends.push_back(B);}};
struct FBrick {FWalk Pavements;V Site; TArray<FSpindle> Pitches; TArray<V> Fans; int LOD=2;};
struct FPen {FBrick& BlockData; void Basis(V,V,int,bool){}};
static void DressPitch(FPen&,const FSpindle&){}
static void DewFan(FPen&,V,V,int){}
'''
test=r'''
int main(){
    FILE* ledger=nullptr;
    assert(fopen_s(&ledger,"Market.tsv","wb")==0 && ledger);
    int gardens=0,markets=0,complete=0,stalls=0,shelters=0,worst=0,histogram[4]={};
    std::set<std::string> titles;
    int central=0,samples=0;
    double least=100.;
    for(int I=-298;I<=298;I++)for(int J=-307;J<=307;J++){
        int Salt=Key(I,J,1103);
        if(Salt%27)continue;
        V Site=Survey(I,J);
        if(FMath::Abs(Site.X)>East || FMath::Abs(Site.Y)>North || Outwash(Site))continue;
        auto R=Streets(I,J,Site);
        auto Plan=Footprint(R,true);
        if(Plan.Num()<3)continue;
        ++gardens;
        FBrick B;B.Site=Site;FPen Pen{B};
        double Radius=100.;
        for(auto& Route:R)Radius=FMath::Min(Radius,Route.Plane-Route.Road-Route.Walk-1.);
        SpindleRows(Pen,R,Plan,Salt,Radius,I,J);
        int n=B.Pitches.Num();
        if(n || B.Fans.Num()){
            std::fprintf(ledger,"B\t%d\t%d\t%.5f\t%.5f\t%.5f\n",I,J,Site.X,Site.Y,Radius);
            for(const auto& q:Plan)std::fprintf(ledger,"K\t%.5f\t%.5f\n",q.X+Site.X,q.Y+Site.Y);
            for(const auto& q:B.Fans)std::fprintf(ledger,"D\t%.5f\t%.5f\n",q.X,q.Y);
            for(const auto& pitch:B.Pitches)
                std::fprintf(ledger,"S\t%.5f\t%.5f\t%.5f\t%.5f\t%d\t%s\n",pitch.Centre.X,pitch.Centre.Y,pitch.Axis.X,pitch.Axis.Y,pitch.Trade,pitch.Title.value.c_str());
        }
        markets+=n>0;stalls+=n;complete+=n>=4;shelters+=B.Fans.Num();worst=std::max(worst,n);
        if((I==-12&&(J==4||J==3))||(I==-11&&J==3))central+=n;
        std::vector<FObstacle> occupied;
        assert(B.Pavements.Ends.size()==4*n);
        int index=0;
        for(const auto& p:B.Pitches){
            assert(p.Trade>=0 && p.Trade<4);
            assert(titles.insert(p.Title.value).second);
            ++histogram[p.Trade];
            FObstacle box{p.Centre,p.Axis,V(2.91,2.97)};
            for(const auto& other:occupied)assert(!Overlaps(box,other));
            occupied.push_back(box);
            for(int corner=0;corner<4;++corner){
                const V q=B.Pavements.Ends[index++]-Site;
                assert(box.Contains(q+Site));
                assert(q.Size()>Radius);
                for(const auto& w:R){
                    const double gap=w.Plane-w.Road-w.Walk-Dot(q,w.Normal);
                    least=std::min(least,gap);assert(gap>.95);
                }
                ++samples;
            }
        }
        std::vector<V> others;
        for(const auto& fan:B.Fans){
            const V rel=fan-Site;
            assert(rel.Size()>Radius+6.4);
            for(const auto& w:R)assert(w.Plane-w.Road-w.Walk-Dot(rel,w.Normal)>6.4);
            for(const auto& box:occupied)assert((fan-box.Mid).Size()>box.Half.Size()+5.2);
            for(const auto& o:others)assert((fan-o).Size()>11.);
            others.push_back(fan);
        }
    }
    assert(std::fclose(ledger)==0);
    assert(central==34 && worst==16 && titles.size()==stalls && markets*20<gardens);
    std::printf("{\"gardens\":%d,\"markets\":%d,\"fourTrades\":%d,\"distinctTitles\":%d,\"pitches\":%d,\"shelters\":%d,\"byTrade\":[%d,%d,%d,%d],\"endpoints\":%d,\"leastWalkMarginMetres\":%.6f}\n",
        gardens,markets,complete,int(titles.size()),stalls,shelters,histogram[0],histogram[1],histogram[2],histogram[3],samples,least);
}
'''
def source():
    b=(SRC/'Borough.cpp').read_text(encoding='utf-8-sig')
    m=(SRC/'Spindle.inl').read_text(encoding='utf-8-sig')
    names=(SRC/'BoroughLetters.inl').read_text(encoding='utf-8-sig')
    register=names[names.index('namespace RegisterNames'):names.index('static FString TradingName')]
    def between(a,z):return b[b.index(a):b.index(z,b.index(a))]
    return '\n'.join([prefix,between('constexpr double East','static double Height('),
        between('struct FObstacle','struct FLot'),between('struct FSpindle','struct FBrick'),
        between('struct FWay\n','static double Density('),between('static bool Outwash','#include "BoroughCensus'),
        adapters,register,m[m.index('static void SpindleRows'):],test])
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'Survey.cpp').write_text(source(),encoding='utf-8')
    compiler=shutil.which('cl')
    options=[]
    if not compiler:
        tool=R/'.deps/AutoSDK/HostWin64/Win64/VS2026/14.50.35717'
        sdk=R/'.deps/sdk/c'
        compiler=tool/'bin/Hostx64/x64/cl.exe'
        options=['/I'+str(x) for x in (tool/'include',sdk/'Include/10.0.26100.0/ucrt')]
        options+=['/link']+['/LIBPATH:'+str(x) for x in (tool/'lib/x64',sdk/'Lib/10.0.26100.0/ucrt/x64',sdk/'Lib/10.0.26100.0/um/x64')]
    subprocess.run([compiler,'/nologo','/std:c++20','/EHsc','/O2','/MT','/utf-8','Survey.cpp',*options],cwd=OUT,check=True)
    data=json.loads(subprocess.check_output([OUT/'Survey.exe'],cwd=OUT))
    assert sum(data['byTrade'])==data['pitches']==data['distinctTitles']
    assert data['endpoints']==4*data['pitches'] and data['leastWalkMarginMetres']>.95
    rows=[]
    for line in (OUT/'Market.tsv').read_text().splitlines():
        k,*args=line.split('\t')
        if k=='B':
            i,j,x,y,r=map(float,args)
            block=dict(site=[int(i),int(j)],xy=[x,y],radius=r,kerb=[],taps=[],stalls=[])
            rows.append(block)
        elif k=='K':block['kerb'].append(list(map(float,args)))
        elif k=='D':block['taps'].append(list(map(float,args)))
        elif k=='S':block['stalls'].append([*map(float,args[:4]),int(args[4]),args[5]])
        else:raise ValueError(k)
    assert sum(bool(m['stalls']) for m in rows)==data['markets'] and sum(len(m['stalls']) for m in rows)==data['pitches']
    assert len({s[5] for m in rows for s in m['stalls']})==data['pitches']
    assert sum(len(m['taps']) for m in rows)==data['shelters']
    studio.write(OUT/'Parcels.json',json.dumps(rows,separators=(',',':'))+'\n')
    studio.write(R/'Previews/Studio/Markets.js','const parcels='+json.dumps(rows,separators=(',',':'))+';\n')
    print(data)
    studio.write(OUT/'Counts.json',json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
