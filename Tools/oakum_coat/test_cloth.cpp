// Checks the coat's solver and the game's adapter without the engine and without the art.
// g++ -std=c++20 -O2 -o /tmp/coat Tools/oakum_coat/test_cloth.cpp && /tmp/coat
// The cage here is a plain made-up skirt round two round legs. The real one lies with the content.
#include "engine_stub.h"
std::string CAGE,FOLDS[2];USkeletalMesh *COAT,*OUTFIT[2];
#include "../../Source/Torrid/PlayerCoat.inl"
using namespace OakumCoat;
static int Failed=0;
static void Check(bool Ok,const char* What,double Value){printf("%s  %s (%.4g)\n",Ok?"ok  ":"FAIL",What,Value);Failed+=!Ok;}

constexpr int Around=16,Down=8,Points=Around*Down;
static double Turn(int c){return (c+.5)*6.283185307/Around;}
static std::string MakeCage()
{
    std::string s="OAKUMCOAT 2\n";char b[400];
    auto Add=[&](const char* f,auto... v){snprintf(b,sizeof b,f,v...);s+=b;};
    std::string str,shr,bnd,edge;int ns=0,nh=0,nb=0;
    auto At=[](int c,int r){return r*Around+(c+Around)%Around;};
    auto Put=[](std::string& to,std::initializer_list<int> v){for(int i:v)to+=std::to_string(i)+" ";to+="\n";};
    for(int r=0;r<Down;++r)for(int c=0;c<Around;++c)
    {
        Put(str,{At(c,r),At(c+1,r)});++ns;Put(bnd,{At(c-1,r),At(c,r),At(c+1,r)});++nb;
        if(r+1<Down){Put(str,{At(c,r),At(c,r+1)});Put(shr,{At(c,r),At(c+1,r+1)});Put(shr,{At(c+1,r),At(c,r+1)});++ns;nh+=2;}
        if(r&&r+1<Down){Put(bnd,{At(c,r-1),At(c,r),At(c,r+1)});++nb;}
    }
    Add("%d %d %d %d 0 0 2\n",Points,ns,nh,nb);
    for(int r=0;r<Down;++r)for(int c=0;c<Around;++c)
    {
        const double a=Turn(c),R=19.+r*.4;
        Add("%.4f %.4f %.4f %.3f 1 0 0 0 0 0 %d %d %d %d\n",R*std::sin(a),-R*std::cos(a),90.-5.*r,r==0?1.:r==1?.3:0.,At(c-1,r),At(c+1,r),At(c,r?r-1:0),At(c,r+1<Down?r+1:r));
    }
    s+=str+shr+bnd+"4 8\n";
    for(int l=0;l<2;++l)
    {
        Add("%d %g 0 92 0 0 -1 1 0 0 0 1 0 45 0 1\n",l?3:2,l?9.:-9.);
        for(int i=0;i<4;++i){for(int j=0;j<8;++j)Add("%g ",8.);s+="\n";}
    }
    // One rope of six points on the front, from one coat particle to another.
    Add("%d\n6 1.4 5\n",1);
    for(int i=0;i<6;++i){const double t=i/5.;Add("%.4f %.4f %.4f %d 0\n",-6.+12.*t,-22.,80.-14.*t*(1.-t),At(t<.5?-1:0,2));}
    return s;
}
static Pose Lean(double x,double swing,double y)
{
    // A leg swinging about its hip at z 92.
    Pose P;P.Q={std::sin(swing/2),0,0,std::cos(swing/2)};const V3 H(x,0,92);P.T=H-P.Q.Turn(H)+V3(0,y,0);return P;
}
static void Stride(Pose* P,double t,double Speed)
{
    const double y=t<3.?-Speed*t:-450.-Speed*(t-3.),a=.45*std::sin(t*6.);
    for(int i=0;i<6;++i)P[i]=Lean(0,0,y);
    P[2]=P[4]=Lean(-9,a,y);P[3]=P[5]=Lean(9,-a,y);
}
struct FMade{std::vector<std::string> n;std::vector<int> p;std::vector<V3> at;};
static USkeletalMesh* Mesh(const FMade& m)
{
    auto* M=new USkeletalMesh;std::vector<FTransform> C;
    for(size_t i=0;i<m.n.size();++i)
    {
        const double a=.3*double(i),b=.2*double(i); // any bone rolls at all
        const FQuat Q=FQuat(0,0,std::sin(a),std::cos(a))*FQuat(std::sin(b),0,0,std::cos(b));
        C.push_back({Q,FPlayerCoat::Out(m.at[i])});
        M->S.n.push_back(m.n[i]);M->S.p.push_back(m.p[i]);M->S.r.v.push_back(m.p[i]<0?C[i]:C[i].GetRelativeTransform(C[size_t(m.p[i])]));
    }
    return M;
}
int main()
{
    CAGE=MakeCage();
    auto C=std::make_unique<Cloth>();
    const bool Loads=C->Load(CAGE.c_str());Check(Loads&&C->Bones()==Points+6,"the cage loads: bones",C->Bones());
    Check(!std::make_unique<Cloth>()->Load(CAGE.substr(0,CAGE.size()/2).c_str()),"half a cage is refused",0);
    double M[3][3],Off=0;
    for(int i=0;i<C->Bones();++i){C->Turned(i,M);for(int r=0;r<3;++r)for(int c=0;c<3;++c)Off=std::fmax(Off,std::fabs(M[r][c]-(r==c)));}
    Check(Off<1.e-9,"nothing is turned in the cut pose, straight after loading",Off);

    Pose P[6];Stride(P,0,0);C->Reset(P);
    for(int k=0;k<900;++k)C->Advance(P,1./60,{});
    V3 Was[Cloth::MaxNodes];for(int i=0;i<C->Bones();++i)Was[i]=C->X[i];
    for(int k=0;k<60;++k)C->Advance(P,1./60,{});
    double Still=0;for(int i=0;i<C->Bones();++i)Still=std::fmax(Still,Len(C->X[i]-Was[i]));
    Check(Still<.02,"it comes to rest: cm moved in the last second",Still);

    for(double Rate:{120.,60.,30.,12.})
    {
        C->Load(CAGE.c_str());double Deep=0,Far=0;Stride(P,0,0);C->Reset(P);
        for(int k=1;k<Rate*6;++k){Stride(P,k/Rate,k<Rate*3?150.:600.);C->Advance(P,1./Rate,{300,0,0});if(k>Rate*.5)Deep=std::fmax(Deep,C->Deepest);
            for(int i=0;i<C->Bones();++i)Far=std::fmax(Far,Len(C->X[i]-P[0].At(C->RestAt(i))));}
        char s[90];snprintf(s,sizeof s,"walk, run and wind at %.0f frames a second: cm into a leg",Rate);Check(Deep<2.,s,Deep);
        snprintf(s,sizeof s,"   and cm from where it was cut");Check(Far<60.&&Far==Far,s,Far);
    }
    Stride(P,0,0);for(auto& p:P)p.T+=V3(5000,0,0);C->Advance(P,1./60,{});
    double Jump=0;for(int i=0;i<Points;++i)Jump=std::fmax(Jump,Len(C->X[i]-P[0].At(C->RestAt(i))));
    Check(Jump<12.,"a door 50 m away brings the coat along",Jump);

    // He faces about in .13 s while walking. How far out does the hem go?
    double Up[3]={};
    for(int Way=0;Way<3;++Way)
    {
        C->Load(CAGE.c_str());if(Way==1)C->Set.Whirl=C->Set.Lurch=1.e9;Stride(P,0,0);C->Reset(P);
        for(int k=1;k<240;++k)
        {
            Stride(P,k/60.,150.);const double a=Way==2?0.:3.14159265*std::fmin(1.,std::fmax(0.,(k-120)/8.));const Quat R{0,0,std::sin(a/2),std::cos(a/2)};
            for(auto& p:P){const Quat q=p.Q;p.Q={R.w*q.x+R.x*q.w+R.y*q.z-R.z*q.y,R.w*q.y-R.x*q.z+R.y*q.w+R.z*q.x,R.w*q.z+R.x*q.y-R.y*q.x+R.z*q.w,R.w*q.w-R.x*q.x-R.y*q.y-R.z*q.z};p.T=R.Turn(p.T-V3(0,-300,0))+V3(0,-300,0);}
            C->Advance(P,1./60,{});if(k>120)for(int i=0;i<Around;++i){const V3 d=C->X[(Down-1)*Around+i]-P[0].At({0,0,91});Up[Way]=std::fmax(Up[Way],std::sqrt(d.x*d.x+d.y*d.y));}
        }
    }
    C->Set=Settings();
    Check(Up[0]<Up[2]+6.&&Up[1]>Up[0]+4.,"facing about at once throws the hem little further than walking: cm further out",Up[0]-Up[2]);
    printf("      (felt in full it would be %.1f)\n",Up[1]-Up[2]);

    // A thigh kicks up under the skirt as fast as in his run. How high does the hem sail?
    double High[2]={};
    for(int Way=0;Way<2;++Way)
    {
        C->Load(CAGE.c_str());C->Set.Loft=Way?Settings().Loft:0.;Stride(P,0,0);C->Reset(P);
        for(int k=1;k<150;++k)
        {
            Stride(P,0,0);const double t=std::fmin(1.,std::fmax(0.,(k-60)/6.)),a=1.1*t*(k<66?1.:std::fmax(0.,1.-(k-66)/12.));
            for(int b:{3,5}){P[b].Q={std::sin(a/2),0,0,std::cos(a/2)};P[b].T=V3(9,0,92)-P[b].Q.Turn(V3(9,0,92));}
            C->Advance(P,1./60,{});if(k>60)for(int i=0;i<Around;++i)High[Way]=std::fmax(High[Way],C->X[(Down-1)*Around+i].z-P[0].T.z-55.);
        }
    }
    C->Set=Settings();
    printf("      (without resistance to rising: %.1f)\n",High[0]);
    Check(High[1]<High[0]-3.&&High[1]>2.,"thrown up, the hem swings but doesn't sail: cm up",High[1]);

    // A hand pressed against the side of the coat.
    double In[2]={};
    for(int Hands=0;Hands<2;++Hands){C->Load(CAGE.c_str());Stride(P,0,0);C->Reset(P);
    for(int k=0;k<120;++k){const V3 A(24.-k*.03,-3.9,80),B(24.-k*.03,-3.9,66);const double R=2.7;C->Arms(Hands,&A,&B,&R);C->Advance(P,1./60,{});
        for(int i=0;i<Points;++i){const V3 d=C->X[i]-V3(A.x,A.y,std::fmin(80.,std::fmax(66.,C->X[i].z)));In[Hands]=std::fmax(In[Hands],R-Len(d));}}}
    Check(In[0]>1.,"a hand the coat isn't told about goes through it: cm",In[0]);Check(In[1]<.6,"a hand it is told about pushes it aside: cm left inside",In[1]);

    // The adapter must give what the solver gives, whatever the bones' own axes are.
    FMade B{{"pelvis","spine","thigh_L","shin_L","thigh_R","shin_R","lower_L","hand_L","digit2_2_L","lower_R","hand_R","digit2_2_R"},{-1,0,0,2,0,4,1,6,7,1,9,10},
        {{0,0,92},{0,0,104},{-9,0,92},{-9,0,50},{9,0,92},{9,0,50},{-60,0,113},{-70,0,87},{-72,0,72},{60,0,113},{70,0,87},{72,0,72}}};
    USkeletalMesh* Body=Mesh(B);
    C->Load(CAGE.c_str());for(int i=0;i<C->Bones();++i){char n[16];snprintf(n,sizeof n,"coat_%03d",i);B.n.push_back(n);B.p.push_back(0);B.at.push_back(C->RestAt(i));}
    COAT=Mesh(B);
    UPoseableMeshComponent Legs;Legs.SetSkinnedAssetAndUpdate(Body);AActor Owner;FPlayerCoat Coat;
    Check(Coat.Init(&Owner,&Legs),"the adapter takes the mesh",0);
    double Place=0,Bent=0;std::vector<FTransform> RestB,RestC;
    for(int i=0;i<Body->S.GetNum();++i)RestB.push_back(FPlayerCoat::Component(Body->S.r,Body->S,i));
    for(int i=0;i<COAT->S.GetNum();++i)RestC.push_back(FPlayerCoat::Component(COAT->S.r,COAT->S,i));
    const int Part[12]={0,1,2,4,3,5,1,1,1,1,1,1};
    for(int k=0;k<240;++k)
    {
        Stride(P,k/60.,150.);
        const FTransform World(FQuat(0,0,std::sin(.4),std::cos(.4)),FVector(300.,-k*2.,20.));
        std::vector<FTransform> W;
        for(int i=0;i<12;++i)
        {
            const Pose& p=P[Part[i]];const FQuat Q(-p.Q.x,p.Q.y,-p.Q.z,p.Q.w);
            W.push_back({Q*RestB[size_t(i)].Q,Q.RotateVector(RestB[size_t(i)].T)+FPlayerCoat::Out(p.T)});
            const int Up=Body->S.p[size_t(i)];const FTransform L=W.back().GetRelativeTransform(World);
            Legs.BoneSpaceTransforms[i]=Up<0?L:W.back().GetRelativeTransform(W[size_t(Up)]);
        }
        Legs.Q=World.Q;Coat.Solve(&Legs,World.T,1./60,k==0);
        if(k==0)C->Reset(P);else C->Advance(P,1./60,{});
        for(int i=0;i<C->Bones();++i)
        {
            const FTransform T=FPlayerCoat::Component(Coat.Skirt->BoneSpaceTransforms,COAT->S,12+i)*World;
            Place=std::fmax(Place,(T.T-FPlayerCoat::Out(C->X[i])).Size());C->Turned(i,M);
            const FVector v=(T.Q*RestC[size_t(12+i)].Q.Inverse()).RotateVector({0,0,1});
            Bent=std::fmax(Bent,(v-FVector(M[0][2],-M[1][2],M[2][2])).Size());
        }
    }
    Check(Place<.01,"adapter against solver: cm",Place);Check(Bent<.001,"adapter against solver: turn",Bent);
    // Looking down, the torso stays on in its cut material; seen whole, it wears its own again.
    auto& Worn=*Coat.Skirt.Get();Worn.Slots.v={FName("CC_Skirt"),FName("CC_Upper")};
    USkinnedMeshComponent Old;Old.Slots.v={FName("OL_Sable"),FName("OL_Buff")};TArray<USkinnedMeshComponent*> All;All.v={&Old};
    Coat.Dress(All,true,false,false);const bool Down=!Worn.Hidden[1]&&Worn.Worn[1]&&!Worn.Worn.count(0)&&Old.Hidden[0]&&!Old.Hidden[1];
    Coat.Dress(All,true,true,true);Check(Down&&!Worn.Hidden[1]&&!Worn.Worn[1],"looking down keeps the torso, without its sleeves",0);
    // Going outside, the body jumps to where it trails the game's position. The skirt must come along without a swing.
    {
        double Swing[2]={0.,0.};
        for(int Change=0;Change<2;++Change)
        {
            Coat.Dress(All,true,true,true);Coat.Solve(&Legs,FVector(0.,0.,0.),1./60,true);
            std::vector<V3> Was(Coat.Cloth->X,Coat.Cloth->X+Coat.Cloth->Bones());
            if(Change){Coat.Dress(All,true,false,false);Coat.Dress(All,true,true,true);}
            Coat.Solve(&Legs,FVector(17.,0.,0.),1./60,false);
            for(size_t I=0;I<Was.size();++I)Swing[Change]=std::fmax(Swing[Change],Len(Coat.Cloth->X[I]-Was[I]-V3{17.,0.,0.}));
        }
        Check(Swing[0]>1.&&Swing[1]<1.e-9,"a change of view doesn't throw the skirt: cm it would lag without the reset",Swing[0]);
    }
    Coat.Waist.Reset();Coat.Dress(All,true,false,false);Check(Worn.Hidden[1],"without that material the torso is left out",0);

    // The new coat and trousers. Whatever the bones' own axes, the folds must get the turns the simulation was taught with.
    {
        FMade H{{"pelvis","spine","chest","clavicle_L","upper_L","lower_L","clavicle_R","upper_R","lower_R","thigh_L","shin_L","thigh_R","shin_R"},{-1,0,1,2,3,4,2,6,7,0,9,0,11},
            {{0,0,92},{0,0,104},{0,0,125},{-4,0,142},{-16,0,140},{-40,0,120},{4,0,142},{16,0,140},{40,0,120},{-9,0,92},{-9,0,50},{9,0,92},{9,0,50}}};
        USkeletalMesh* Him=Mesh(H);Him->N="SK_Rigger_Legs";UPoseableMeshComponent Lead;Lead.SetSkinnedAssetAndUpdate(Him);
        const auto File=[](int In,int Seed){std::string F("OFLD");const int N=6,K=4,Head[5]={1,In,N,K,2};F.append((const char*)Head,20);auto Put=[&F](float X){F.append((const char*)&X,4);};
            for(int I=0;I<In*6;++I)Put(I<In*3?0.f:1.f);
            unsigned R=unsigned(Seed);const auto Next=[&R]{R=R*1103515245u+12345u;return float((R>>16)%2000)/1000.f-1.f;};
            for(int S=0;S<2;++S){Put(1);for(int I=0;I<In*3*N+N+N*N+N+N*K+K;++I)Put(Next()*.5f);for(int I=0;I<K;++I)Put(4);}return F;};
        FOLDS[0]=File(24,1);FOLDS[1]=File(12,2);{std::string Kept;std::swap(Kept,FOLDS[1]);FPlayerOutfit Half;OUTFIT[0]=OUTFIT[1]=new USkeletalMesh;Check(!Half.Init(&Owner,&Lead)&&!Half.Worn(),"with one garment's folds missing, none is worn",0);std::swap(Kept,FOLDS[1]);}
        OUTFIT[0]=new USkeletalMesh;OUTFIT[1]=new USkeletalMesh;
        FPlayerOutfit Fit;Check(Fit.Init(&Owner,&Lead),"the new outfit takes its meshes and folds",Fit.Coat.Amount.Num());Fit.Show(true,true,true);
        OakumFolds::FGarment Same[2];Same[0].Load(FOLDS[0].data(),FOLDS[0].size());Same[1].Load(FOLDS[1].data(),FOLDS[1].size());double Off=0,Moved=0;
        for(int k=0;k<120;++k)
        {
            Quat Q[13];std::vector<FTransform> W;
            for(int i=0;i<13;++i)
            {
                const double a=.7*std::sin(k*.05+i*1.7),x=std::sin(i*2.1),y=std::cos(i*1.3),z=.4,n=std::sin(a/2)/std::sqrt(x*x+y*y+z*z);Q[i]={x*n,y*n,z*n,std::cos(a/2)};
                const FTransform R0=FPlayerCoat::Component(Him->S.r,Him->S,i);W.push_back({FQuat(-Q[i].x,Q[i].y,-Q[i].z,Q[i].w)*R0.Q,R0.T});const int Up=Him->S.p[size_t(i)];Lead.BoneSpaceTransforms[i]=Up<0?W.back():W.back().GetRelativeTransform(W[size_t(Up)]);
            }
            Fit.Solve(&Lead,1./60,k==0);float A[36];const int Pair[12][2]={{0,1},{1,2},{2,3},{3,4},{4,5},{2,6},{6,7},{7,8},{0,9},{9,10},{0,11},{11,12}};
            for(int i=0;i<12;++i){const Quat&p=Q[Pair[i][0]],&c=Q[Pair[i][1]];OakumFolds::Vector({p.x,p.y,p.z,p.w},{c.x,c.y,c.z,c.w},A+i*3);}
            Same[0].Step(A,1/60.f);Same[1].Step(A+24,1/60.f);
            for(int g=0;g<2;++g){auto& Piece=g?Fit.Trousers:Fit.Coat;int i=0;for(auto& S:Piece.Mesh->Shapes){Off=std::fmax(Off,std::fabs(S.Value-Same[g].Amount[size_t(i)]));Moved=std::fmax(Moved,std::fabs(S.Value));++i;}}
        }
        Check(Off<1.e-4&&Moved>.01,"the folds follow the same turns as in the simulation: largest difference",Off);
        USkinnedMeshComponent Belt,Boot,Sleeve;USkeletalMesh Kind[3];const char* Kinds[3]={"SK_Rigger_Belt","SK_Rigger_Boot","SK_Rigger_Sleeves"};int n=0;
        for(auto* X:{&Belt,&Boot,&Sleeve}){Kind[n].N=Kinds[n];X->M=&Kind[n++];X->Slots.v={FName("OL_Sable"),FName("OC_Citizen")};X->SetupAttachment(&Legs);}
        for(const bool Own:{false,true})
        {
            OWNCAGE=Own;READ.clear();FPlayerCoat Try;Try.Init(&Owner,&Lead);   // a body with all the outfit's bones; only the choice of file counts here
            Check(READ==(Own?"P/OakumClockHelmet/Content/Outfit/OakumCoat.cage":"P/OakumClockHelmet/Content/Coat/OakumCoat.cage"),Own?"an outfit with a cage of its own uses it":"an outfit without one uses the cloth coat's",Own);
        }
        OWNCAGE=false;
        FPlayerCoat Whole;Whole.Init(&Owner,&Legs);Whole.Outfit=Fit;Whole.Skirt->Slots.v={FName("CC_Skirt"),FName("CC_Supplied"),FName("CC_Upper")};All.v={&Belt,&Sleeve};
        Whole.Dress(All,true,true,true);auto& S=Whole.Skirt->Hidden;
        Check(Belt.Hidden[0]&&Belt.Hidden[1]&&!Boot.Hidden[0]&&!Boot.Hidden[1]&&Sleeve.Hidden[0]&&!Sleeve.Hidden[1]&&!S[0]&&S[1]&&S[2],"the old coat, belt and trousers give way, boots and cuffs stay",0);
        Whole.Dress(All,false,true,true);Check(!Belt.Hidden[0]&&!Belt.Hidden[1]&&!Sleeve.Hidden[0]&&!Whole.Outfit.Coat.Mesh->Seen,"and come back in the fitting view",0);
    }
    printf(Failed?"%d checks FAILED\n":"all checks passed\n",Failed);return Failed?1:0;
}
