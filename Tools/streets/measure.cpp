#include "shim.h"
#include "layout.inc"   // cut out of Source/Torrid by measure_streets.py
// What is NOT here: parks, stalls, halls, gates and kerb furniture. A block marked
// Green has no ordinary lots, but the game builds a park or market on it.
static const double Depth[]={3,5,8,10};   // how far behind the building line a wall still counts
struct Cell{FBrick B;TArray<FWay>R;TArray<V>Edge,Plan;bool Green=false,Out=false;};
static std::map<int64,std::unique_ptr<Cell>>Cache;
static Cell*Make(int I,int J){auto c=std::make_unique<Cell>();V S=Survey(I,J);c->B.Site=S;c->R=Streets(I,J,S);
 c->Edge=Footprint(c->R,false);c->Plan=Footprint(c->R,true);int K=Key(I,J,1103);c->Out=Outwash(S);c->Green=K%27==0;
 if(!c->Out&&!c->Green&&c->Plan.Num()>2)Subdivide(c->B,c->R,c->Plan,K);return c.release();}
static Cell&At(int I,int J){int64 k=(int64)(I+5000)*20000+(J+5000);auto&p=Cache[k];if(!p)p.reset(Make(I,J));return*p;}
static double Hit(const FLot&L,V O,V D){V Y=Left(L.X),C=L.Front+Y*(L.Depth*.5)-O;double t0=0,t1=1e9;
 for(int k=0;k<2;k++){V A=k?Y:L.X;double h=(k?L.Depth:L.Width)*.5,c=Dot(C,A),d=Dot(D,A);
  if(std::fabs(d)<1e-9){if(std::fabs(c)>h)return 1e9;continue;}double a=(c-h)/d,b=(c+h)/d;if(a>b)std::swap(a,b);t0=std::max(t0,a);t1=std::min(t1,b);}
 return t0<=t1?t0:1e9;}
static double Cast(int I,int J,int N,V O,V D,const FLot**Who=nullptr){double best=1e9;
 for(int a=I-N;a<=I+N;a++)for(int b=J-N;b<=J+N;b++){Cell&c=At(a,b);V s=c.B.Site-O;double t=Dot(s,D);if(t<-160||t>best+160||std::fabs(Dot(s,Left(D)))>160)continue;
  for(auto&L:c.B.Lots){double h=Hit(L,O,D);if(h<best){best=h;if(Who)*Who=&L;}}}return best;}
struct Rows{std::vector<double>w[4],h,ratio,sight,gap,len;long samples=0,walls=0,corner=0,cornerOpen=0,rep=0,pairs=0,roof=0;
 long lots=0,mid=0,tall=0,faceTall=0,faceMid=0,faceUp=0,doors=0,shut=0,both=0,across=0,at[4]={},cornerAt[4]={},ang[3]={},angOpen[3]={};double area=0,built=0,open=0,face=0,hidden=0,line=0;long fronts=0,five=0,fiveTrade=0,fiveRoof=0;long cells=0,greens=0;long kind[8]={};};
static double Q(std::vector<double>v,double q){if(v.empty())return-1;std::sort(v.begin(),v.end());return v[(size_t)(q*(v.size()-1))];}
static void Take(Rows&r,int I,int J){Cell&c=At(I,J);if(c.Out||c.Edge.Num()<3)return;r.cells++;
 double A=0;for(int k=0;k<c.Edge.Num();k++){V a=c.Edge[k],b=c.Edge[(k+1)%c.Edge.Num()];A+=.5*(a.X*b.Y-a.Y*b.X);}A=std::fabs(A);r.area+=A;
 if(c.Green){r.greens++;r.open+=A;}
 for(auto&L:c.B.Lots){r.lots++;r.kind[L.Kind]++;r.built+=L.Width*L.Depth;r.mid+=L.Floors>=8&&L.Floors<17;r.tall+=L.Floors>=17;}
 // Side and back wall that another building covers, in storey-metres, and doors
 // with no room for a person (radius .22 m) standing .86 m outside.
 for(auto&L:c.B.Lots){V Y=Left(L.X);r.face+=2*(L.Width+L.Depth)*L.Floors;r.doors++;V P=L.Front-Y*.86;bool no=false;
  auto In=[&](const FLot&o,V q,double e){V d=q-o.Front;double u=Dot(d,o.X),v=Dot(d,Left(o.X));return std::fabs(u)<=o.Width*.5+e&&v>=-e&&v<=o.Depth+e;};
  for(auto&o:c.B.Lots)if(&o!=&L&&In(o,P,.22)){no=true;break;}r.shut+=no;
  auto Cover=[&](V q){int f=0;for(auto&o:c.B.Lots)if(&o!=&L&&In(o,q,0))f=std::max(f,o.Floors);return std::min(f,L.Floors);};
  for(int k=0;k<12;k++){double v=(k+.5)/12*L.Depth,u=((k+.5)/12-.5)*L.Width;for(int s:{-1,1})r.hidden+=Cover(L.Front+L.X*(s*(L.Width*.5+.12))+Y*v)*L.Depth/12;
   r.hidden+=Cover(L.Front+L.X*u+Y*(L.Depth+.12))*L.Width/12;}}
 // Frontage: walk the block's own building line (kerb less pavement). A block
 // built up to the pavement all round scores 100. Junctions are not counted.
 if(!c.Green){TArray<V>F={{-260,-260},{260,-260},{260,260},{-260,260}};for(auto&W:c.R)Clip(F,W.Normal,W.Plane-W.Road-W.Walk);
  for(int k=0;k<F.Num();k++){V a=F[k],b=F[(k+1)%F.Num()];double L=(b-a).Size();if(L<12)continue;V X=(b-a)/L,In=Left(X);
   auto Bucket=[&](V p,V q,V s){double A=std::acos(std::max(-1.,std::min(1.,Dot((p-q).GetSafeNormal(),(s-q).GetSafeNormal()))))*57.29578;return A<75?0:A<=105?1:2;};
   int N=F.Num(),near=Bucket(F[(k+N-1)%N],a,b),far=Bucket(a,b,F[(k+2)%N]);
   const FLot*prev=nullptr;double open=-1;std::vector<const FLot*>row;r.line+=L;
   for(double t=.25;t<L;t+=.5){const FLot*n=nullptr;V O=c.B.Site+a+X*t-In*.05;double d=1e9;for(auto&l:c.B.Lots){double h=Hit(l,O,In);if(h<d){d=h;n=&l;}}
    bool w=d<=3.;r.samples++;r.walls+=w;bool cor=t<8||t>L-8;for(int q=0;q<4;q++)r.at[q]+=d<=Depth[q];if(cor){r.corner++;r.cornerOpen+=!w;for(int q=0;q<4;q++)r.cornerAt[q]+=d>Depth[q];int g=t<8?near:far;r.ang[g]++;r.angOpen[g]+=!w;}
    if(w){if(open>=0&&prev)r.gap.push_back(t-open);open=-1;if(row.empty()||row.back()!=n)row.push_back(n);r.h.push_back(n->Floors*3.6);r.faceTall+=n->Floors>=17;r.faceMid+=n->Floors>=8&&n->Floors<17;r.faceUp+=n->Floors>4;
     if(prev&&prev!=n){r.pairs++;r.rep+=prev->Kind==n->Kind;r.roof+=VeyRoofForm(*prev)==VeyRoofForm(*n);}prev=n;}
    else if(open<0)open=t;}
   // Any five fronts in a row along one side: does a trade or roof come twice?
   r.fronts+=row.size();for(size_t q=0;q+5<=row.size();q++){int a=0,b=0;for(int x=0;x<5;x++)for(int y=x+1;y<5;y++){a|=row[q+x]->Kind==row[q+y]->Kind;b|=VeyRoofForm(*row[q+x])==VeyRoofForm(*row[q+y]);}r.five++;r.fiveTrade+=a;r.fiveRoof+=b;}}}
 for(int k=0;k<c.Edge.Num();k++){V a=c.Edge[k],b=c.Edge[(k+1)%c.Edge.Num()];double L=(b-a).Size();if(L<12)continue;V X=(b-a)/L;
  const FWay&W=On(c.R,(a+b)*.5,false);double Lot=W.Road+W.Walk;r.len.push_back(L);
  for(double t=1;t<L;t+=2.){V O=c.B.Site+a+X*t;const FLot*n=nullptr,*m=nullptr;double in=Cast(I,J,2,O,W.Normal*-1.,&n),out=Cast(I,J,2,O,W.Normal,&m);
   r.across++;if(in<=Lot+3.&&out<=Lot+3.){r.both++;r.w[W.Rank].push_back(in+out);r.ratio.push_back((n->Floors+m->Floors)*1.8/(in+out));}}
  for(double t=L*.25;t<L;t+=L*.5)for(int s:{-1,1})r.sight.push_back(std::min(600.,Cast(I,J,8,c.B.Site+a+X*t,X*s)));
 }}
static void Print(const char*n,Rows&r){printf("{\"place\":\"%s\",\"cells\":%ld,\"open_cells\":%ld,\"buildings\":%ld,\"tower_pct\":%.1f,\"mid_pct\":%.1f,\"tower_front_pct\":%.1f,",n,r.cells,r.greens,r.lots,100.*r.tall/r.lots,100.*r.mid/r.lots,100.*r.faceTall/r.h.size());
 printf("\"wall_pct\":%.1f,\"corner_open_pct\":%.1f,\"height_p50\":%.1f,\"height_p90\":%.1f,\"hw_p50\":%.2f,\"built_pct\":%.1f,\"open_block_pct\":%.1f,",100.*r.walls/r.samples,100.*r.cornerOpen/r.corner,Q(r.h,.5),Q(r.h,.9),Q(r.ratio,.5),100*r.built/r.area,100*r.open/r.area);
 printf("\"width_p50\":[%.1f,%.1f,%.1f,%.1f],\"gap_p50\":%.1f,\"gap_p90\":%.1f,\"edge_p50\":%.0f,\"sight_p50\":%.0f,\"sight_p90\":%.0f,\"same_trade_pct\":%.1f,\"same_roof_pct\":%.1f,",Q(r.w[0],.5),Q(r.w[1],.5),Q(r.w[2],.5),Q(r.w[3],.5),Q(r.gap,.5),Q(r.gap,.9),Q(r.len,.5),Q(r.sight,.5),Q(r.sight,.9),100.*r.rep/r.pairs,100.*r.roof/r.pairs);
 printf("\"wall_pct_within_3_5_8_10m\":[%.1f,%.1f,%.1f,%.1f],\"corner_open_pct_beyond_3_5_8_10m\":[%.1f,%.1f,%.1f,%.1f],\"both_sides_built_pct\":%.1f,",100.*r.at[0]/r.samples,100.*r.at[1]/r.samples,100.*r.at[2]/r.samples,100.*r.at[3]/r.samples,100.*r.cornerAt[0]/r.corner,100.*r.cornerAt[1]/r.corner,100.*r.cornerAt[2]/r.corner,100.*r.cornerAt[3]/r.corner,100.*r.both/r.across);
 printf("\"corner_open_pct_sharp_square_wide\":[%.1f,%.1f,%.1f],\"corner_share_sharp_square_wide\":[%.1f,%.1f,%.1f],",100.*r.angOpen[0]/std::max(1l,r.ang[0]),100.*r.angOpen[1]/std::max(1l,r.ang[1]),100.*r.angOpen[2]/std::max(1l,r.ang[2]),100.*r.ang[0]/r.corner,100.*r.ang[1]/r.corner,100.*r.ang[2]/r.corner);
 printf("\"mid_front_pct\":%.1f,\"front_over_4_storeys_pct\":%.1f,\"wall_storey_m_per_block\":%.0f,\"hidden_wall_pct\":%.1f,\"doors\":%ld,\"doors_blocked\":%ld,\"fronts_per_50m\":%.1f,\"trade_twice_in_five_pct\":%.1f,\"roof_twice_in_five_pct\":%.1f}\n",100.*r.faceMid/r.h.size(),100.*r.faceUp/r.h.size(),r.face/std::max(1l,r.cells-r.greens),100*r.hidden/r.face,r.doors,r.shut,50*r.fronts/r.line,100.*r.fiveTrade/std::max(1l,r.five),100.*r.fiveRoof/std::max(1l,r.five));fflush(stdout);}
static void Census(){long cells=0,parks=0,late=0,lateRetail=0,b=0,fl=0,tw=0,re=0;int hi=0,mx=0;
 for(int I=-298;I<=298;I++)for(int J=-307;J<=307;J++){V O=Survey(I,J);if(FMath::Abs(O.X)>East||FMath::Abs(O.Y)>North||Outwash(O))continue;cells++;
  std::unique_ptr<Cell>c(Make(I,J));if(c->Green){parks++;continue;}mx=std::max(mx,c->B.Lots.Num());
  for(auto&L:c->B.Lots){if(FMath::Abs(L.Front.X)>East-.9||FMath::Abs(L.Front.Y)>North-.9)continue;b++;fl+=L.Floors;if(L.Number>=960){late++;lateRetail+=L.Kind==1;}tw+=L.Floors>=20;hi=std::max(hi,L.Floors);re+=L.Kind==1||L.Kind==6;}}
 printf("{\"census\":true,\"sites\":%ld,\"parks\":%ld,\"buildings\":%ld,\"floors\":%ld,\"towers20\":%ld,\"highest\":%d,\"retail\":%ld,\"max_lots\":%d,\"gap_filled\":%ld,\"gap_filled_retail\":%ld}\n",cells,parks,b,fl,tw,hi,re,mx,late,lateRetail);fflush(stdout);}
int main(int c,char**v){int part=c>1?atoi(v[1]):0;
 if(part==0){Census();return 0;}
 if(part==1){for(auto&s:Stops){Rows r;for(int a=-2;a<=2;a++)for(int b=-3;b<=3;b++)Take(r,s.I+a,s.J+b);Print(s.Name,r);Cache.clear();}return 0;}
 if(part==4){Rows r;int I0=atoi(v[2]),I1=atoi(v[3]),J0=atoi(v[4]),J1=atoi(v[5]);for(int I=I0;I<=I1;I++)for(int J=J0;J<=J1;J++){int K=Key(I,J,1103);fprintf(stderr,"block %d,%d open %d, small hall slot %d, lots %d\n",I,J,K%27==0,K%6==1,At(I,J).B.Lots.Num());Take(r,I,J);}Print("Area",r);return 0;}
 if(part==3){int I0=atoi(v[2]),J0=atoi(v[3]);for(int I=I0-4;I<=I0+4;I++)for(int J=J0-5;J<=J0+5;J++){Cell&c=At(I,J);if(c.Out)continue;printf("{\"i\":%d,\"j\":%d,\"site\":[%.2f,%.2f],\"open\":%d,\"kerb\":[",I,J,c.B.Site.X,c.B.Site.Y,c.Green);
   for(int k=0;k<c.Plan.Num();k++)printf("%s[%.2f,%.2f]",k?",":"",c.Plan[k].X+c.B.Site.X,c.Plan[k].Y+c.B.Site.Y);printf("],\"edge\":[");
   for(int k=0;k<c.Edge.Num();k++)printf("%s[%.2f,%.2f]",k?",":"",c.Edge[k].X+c.B.Site.X,c.Edge[k].Y+c.B.Site.Y);printf("],\"rank\":[");for(int k=0;k<c.Edge.Num();k++)printf("%s%d",k?",":"",On(c.R,(c.Edge[k]+c.Edge[(k+1)%c.Edge.Num()])*.5,false).Rank);printf("],\"lots\":[");
   for(int k=0;k<c.B.Lots.Num();k++){auto&L=c.B.Lots[k];printf("%s[%.2f,%.2f,%.4f,%.4f,%.2f,%.2f,%d,%d]",k?",":"",L.Front.X,L.Front.Y,L.X.X,L.X.Y,L.Width,L.Depth,L.Floors,L.Kind);}printf("]}\n");}return 0;}
 Rows r;for(int I=-298;I<=298;I++)for(int J=-307;J<=307;J++){if(Key(I,J,777)%600)continue;V O=Survey(I,J);if(FMath::Abs(O.X)>East-900||FMath::Abs(O.Y)>North-900)continue;Take(r,I,J);Cache.clear();}Print("Citywide sample",r);}
