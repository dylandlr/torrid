#include "Tide.h"
#include "VeyUI.h"
#include "VeySightCanvas.h"
#include "Misc/Paths.h"
#include "TideAudio.h"
#include "SteamMove.h"
#include "ThirdPersonView.h"
#include "GunTape.h"
#include "Components/PointLightComponent.h"
#include "GameFramework/PlayerController.h"
#include "ProceduralMeshComponent.h"
#include "UnrealClient.h"
#include "InputKeyEventArgs.h"

// SteamPistol.cpp: draws the steam gun in hand, slot 0 or 4. False when it is not one of those or its assets are not installed.
bool TorridSteamPistol(ATidePawn* P,const FVector& At,const FRotator& Angle,FVector& Muzzle);
// The same file: true when that gun has a sound installed for each moving part and plays them itself.
bool TorridSteamVoice(const ATidePawn* P,int32 Weapon);
// True while GunFX.cpp draws that gun's steam, wakes and splashes.
bool TorridSteamClouds(const ATidePawn* P,int32 Weapon);

namespace Chimes
{
    const TCHAR* Gear[]={TEXT("Starling"),TEXT("Sunbell"),TEXT("Crescent"),TEXT("Mallet")};
    const TCHAR* Names[]={TEXT("Black Lacquer"),TEXT("Sunbell"),TEXT("Crescent"),TEXT("Vesper"),TEXT("Capstan")};
    const TCHAR* Acts[]={TEXT("Starshot"),TEXT("Fanburst"),TEXT("CrescentArc"),TEXT("IronPeal"),TEXT("Starshot")};
    const TCHAR* Arts[]={TEXT("Still"),TEXT("Toll"),TEXT("Slip")};
    const TCHAR* Spells[]={TEXT("StillHour"),TEXT("FullToll"),TEXT("SlipWind")};
    constexpr float Delay[]={.215f,.64f,.39f,.83f,.17f};
    constexpr int Kinds=5;
    // Commands 5 to 10 were taken before the fifth weapon came.
    constexpr int Pick(int Weapon){return Weapon==SteamGun::RotarySlot?11:Weapon+1;}
    constexpr int Picked(int Command){return Command>=1&&Command<=4?Command-1:Command==11?SteamGun::RotarySlot:-1;}
    constexpr bool Blade(int Weapon){return Weapon==2||Weapon==3;}
    constexpr double CicadaKg=.06; // of brass and spring
    constexpr float Cost[]={40,55,16};
    FString Id(const TCHAR* Prefix,int I){return FString(Prefix)+FString::FromInt(I);}
    // The steam guns' own cues are installed with their models. Without them, use the older ones.
    FString Cue(const FString& Name,const TCHAR* Older)
    {
        static TMap<FString,bool> Known;
        bool* Have=Known.Find(Name);
        if(!Have)Have=&Known.Add(Name,FPaths::FileExists(FPaths::ProjectContentDir()/TEXT("AudioSource")/(Name+TEXT(".wav"))));
        return *Have?Name:FString(Older);
    }
}

void ATidePawn::BellSound(const TCHAR* Key, const FVector* Impact)
{
    if(Heard())
    {
        if(Impact) Sound->CueAt(Key,*Impact);
        else Sound->Cue(Key);
    }
#if WITH_EDITOR
    if(Shot==TEXT("Reel") && Frame>=1152)
        UE_LOG(LogTemp,Display,TEXT("NINTH SYNC %d %s"),Frame-1152,Key);
#endif
}

void ATidePawn::StartBell(bool Practice)
{
    if(!Shapes.Contains(TEXT("Warden0"))) return;
    auto ReturnAt=Bell.Active?Bell.Home:Position;
    auto ReturnView=Bell.Active?Bell.Facing:View;
    Bell=FBellRun();
    Bell.Active=true; Bell.Practice=Practice;
    Bell.Workshop=Practice?0:WorkshopTrial();
    Bell.Baker=BakerVoice::FVoice(uint32(Clock*977)+1);
    Bell.Swap=float(SteamMove::Rise(0));
    Bell.Home=ReturnAt; Bell.Facing=ReturnView;
    if(!Practice)
    {
        if(Has(TEXT("medic"))) Bell.Flasks++;
        if(!Bell.Workshop && Has(TEXT("chime1"))) Bell.Drops++;
        if(!Bell.Workshop && Has(TEXT("chime2"))) Bell.Flasks++;
        if(!Bell.Workshop && Has(TEXT("chime3"))) Bell.Life+=15;
        if(Has(TEXT("clerk"))) Bell.Drops++;
        if(Has(TEXT("rigger"))) Bell.Life+=20;
    }
    Position={-1345,0,167};View={7,0,0};
    Momentum=FVector2D::ZeroVector;
    Focus=INDEX_NONE;Tip=0;Quiet=0;
    Page(EPage::Walk);
    if(!bTest) Sound->SetTrial(true);
    BellSound(TEXT("TrialIntro"));
    BellSound(TEXT("BellDrive"));
    Bell.Music=12;
    Bell.Hint=TEXT("Break three flights of clock moths. Evade the red charge.");
    if(Bell.Workshop==1)Bell.Hint=TEXT("Counterpoint   /   Moths dive in pairs.");
    if(Bell.Workshop==2)Bell.Hint=TEXT("The spindle   /   Watch the crossing orbits.");
    if(Bell.Workshop==3)Bell.Hint=TEXT("Lost seconds   /   Every flight quickens.");
    Bell.HintTime=3.3f;
}

void ATidePawn::LeaveBell()
{
    if(Bell.Street){StopGuns();return;}
    bool Practice=Bell.Practice, Won=Bell.Result==1;
    if(!bTest) Sound->SetTrial(false);
    Bell.Active=false;
    Position=Bell.Home;View=Bell.Facing;
    Momentum=FVector2D::ZeroVector;
    BellRender(Position,View);
    Page(Practice?EPage::Title:EPage::Walk);
    if(!Practice && Won)
    {
        if(Bell.Workshop)
        {
            Marks.Add(FString::Printf(TEXT("chime%d"),Bell.Workshop));
            Refresh();Checkpoint();
            Notification=Bell.Workshop==1?TEXT("Counterpoint   /   Extra dew at the Ninth Bell"):
                Bell.Workshop==2?TEXT("The spindle   /   Extra flask at the Ninth Bell"):
                TEXT("Lost seconds   /   More life at the Ninth Bell");
            NotifyTime=6;return;
        }
        Marks.Add(TEXT("ninth")); Marks.Add(TEXT("primed"));
        Refresh(); Checkpoint();Notification=TEXT("Bell seal earned. Basin pump primed."); NotifyTime=5;
    }
}

void ATidePawn::BellControl(float Dt,APlayerController* PC)
{
    auto Key=[PC](FKey K){return PC->WasInputKeyJustPressed(K);};
    if(Key(EKeys::V)||Key(EKeys::Gamepad_Special_Left)){LeaveBell();return;}
    if(Bell.Result)
    {
        if(Key(EKeys::Enter)||Key(EKeys::Gamepad_FaceButton_Bottom)||Key(EKeys::Escape))
        {
            if(Bell.Result<0 && !Key(EKeys::Escape)) StartBell(Bell.Practice);
            else LeaveBell();
        }
        return;
    }
    if(Key(EKeys::Escape)||Key(EKeys::Gamepad_Special_Right))
    {
        Bell.Paused=!Bell.Paused;
        if(!bTest && !Bell.Street) Sound->SetTrialPaused(Bell.Paused);
        return;
    }
    if(Bell.Paused)return;
    if(Bell.Street)
    {
        if(!Region){LeaveBell();return;}
        BoroughWalk(PC,Dt);StreetGuns(Dt);
    }
    else
    {
        MoveInCourt(Dt);Bell.Walked=Distance/152.*1.36;
        Position.X=FMath::Clamp(Position.X,-1490.,-1000.);
        Position.Y=FMath::Clamp(Position.Y,-245.,245.);
    }
    Focus=INDEX_NONE;
    int Cmd=0;
    const int Other=Chimes::Pick(Bell.Weapon?0:SteamGun::RotarySlot);
    FKey Numbers[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five};
    for(int i=0;i<Chimes::Kinds;i++) if(Key(Numbers[i])) Cmd=Chimes::Pick(i);
    if(Key(EKeys::MouseScrollUp)||Key(EKeys::Gamepad_FaceButton_Top)) Cmd=Bell.Street?Other:Chimes::Pick((Bell.Weapon+1)%Chimes::Kinds);
    if(Key(EKeys::MouseScrollDown)) Cmd=Bell.Street?Other:Chimes::Pick((Bell.Weapon+Chimes::Kinds-1)%Chimes::Kinds);
    if(Key(EKeys::F)||Key(EKeys::Gamepad_FaceButton_Left)) Cmd=5;
    if(Key(EKeys::RightMouseButton)||Key(EKeys::Gamepad_LeftTrigger)) Cmd=6;
    if(Key(EKeys::SpaceBar)||Key(EKeys::Gamepad_FaceButton_Bottom)) Cmd=7;
    if(Key(EKeys::H)||Key(EKeys::Gamepad_DPad_Down)) Cmd=8;
    if(Key(EKeys::G)||Key(EKeys::Gamepad_DPad_Up)) Cmd=9;
    // Out in the street the right shoulder button is for running.
    if(Key(EKeys::R)||Key(Bell.Street?EKeys::Gamepad_FaceButton_Left:EKeys::Gamepad_RightShoulder)) Cmd=10;
    BellStep(Dt,Cmd,PC->IsInputKeyDown(EKeys::LeftMouseButton)||PC->IsInputKeyDown(EKeys::Gamepad_RightTrigger));
}

void ATidePawn::BellStep(float Dt,int Command,bool Strike)
{
    using namespace Chimes;
    auto& B=Bell;
    if(!B.Active || B.Result || B.Paused)return;
    if(B.Street && Command!=Pick(0) && Command!=Pick(SteamGun::RotarySlot) && Command!=10)Command=0;
    B.Time+=Dt;
    for(auto* Time:{&B.Lock,&B.Shot,&B.Hit,&B.Cast,&B.Freeze,&B.Dodge,&B.Drink,&B.Damage,&B.Swap,&B.Shard,&B.HintTime,&B.Music})
        *Time=FMath::Max(0.f,*Time-Dt);
    if(B.Music==0 && !B.Street){BellSound(TEXT("BellDrive"));B.Music=12;}
    B.Flux=FMath::Min(100.f,B.Flux+Dt*(Has(TEXT("ninth"))&&!B.Practice?11.f:7.f));
    // With a sound for each moving part installed, SteamPistol.cpp plays them on the gun and the single takes below stay silent.
    auto Parts=[&](){return TorridSteamVoice(this,B.Weapon);};
    if(const auto Line=B.Baker.Tick(B.Time,B.Damage>0,false);Line.Number)
    {
        char Name[40];
        const FString File=Cue(FString(BakerVoice::File(Line,Name)),TEXT(""));
        if(**File)BellSound(*File);
    }
    auto Say=[&](BakerVoice::EEvent Event){if(SteamGun::Loads(B.Weapon))B.Baker.Say(Event,B.Weapon!=0,B.Time);};
    if(B.Time<=Dt*1.5f)Say(BakerVoice::EEvent::Draw);
    if(B.Streak && B.Lock==0 && !Strike)
    {
        if(B.Streak>=10)Say(BakerVoice::EEvent::LongBurst);
        B.Streak=0;
    }
    auto Hint=[&](const TCHAR* S){B.Hint=S;B.HintTime=1.36f;};
    int Alive=0;
    auto Hurt=[&](int i,float Hit,bool Stagger)
    {
        if(B.Street)
        {
            auto& C=B.Cicadas[i];
            B.Hit=.15f;C.Health-=Hit;
            if(C.Health<=0)
            {
                C.Up=false;C.Fell=true;
                ++B.Kills;B.Burst=C.At;B.Shard=.46f;BellSound(TEXT("BreakWing"),&C.At);
                bool More=false;
                for(const auto& Other:B.Cicadas)More|=Other.Up;
                Say(More?BakerVoice::EEvent::Kill:BakerVoice::EEvent::Clear);
            }
            else BellSound(TEXT("Shard"),&C.At);
            return;
        }
        auto& M=B.Moths[i];
        B.Hit=.15f;M.Flash=.16f;M.Health-=Hit;
        if(M.Health<=0)
        {
            --Alive;++B.Kills;B.Burst=M.At;B.Shard=.46f;
            B.Flux=FMath::Min(100.f,B.Flux+11);BellSound(TEXT("BreakWing"),&M.At);
            Say(BakerVoice::EEvent::Kill);
        }
        else
        {
            if(Stagger){M.Mode=1;M.Wind=2.3f;}
            BellSound(TEXT("Shard"),&M.At);
        }
    };
    // A steam gun's shot takes its time to arrive. Everything that follows from it, the hit, its sound and the damage, happens there.
    auto SI=[](const FVector& A){return SteamShot::V{A.X*.01,A.Y*.01,A.Z*.01};};
    auto Cm=[](const SteamShot::V& A){return FVector(A.X*100,A.Y*100,A.Z*100);};
    // The square's four moths or the street's twelve cicadas.
    const int Many=B.Street?int(UE_ARRAY_COUNT(B.Cicadas)):int(UE_ARRAY_COUNT(B.Moths));
    FVector Was[UE_ARRAY_COUNT(B.Cicadas)];
    for(int i=0;i<Many;i++)Was[i]=B.Street?B.Cicadas[i].Was:B.Moths[i].At;
    auto Aloft=[&](int i){return B.Street?B.Cicadas[i].Up:B.Moths[i].Health>0;};
    auto Where=[&](int i){return B.Street?B.Cicadas[i].At:B.Moths[i].At;};
    auto Flight=[&]
    {
        for(auto& S:B.Shots)
        {
            if(!S.Live)continue;
            const auto From=S.At;
            const double Left=S.End-S.Age,Go=FMath::Min(double(Dt),Left);
            SteamShot::Fly(S,Go);
            int Target=-1;double First=2;
            for(int i=0;i<Many;i++)
                if(Aloft(i))
                    if(const double T=SteamShot::Meet(From,S.At,SI(Was[i]),SI(Where(i)),B.Street?B.Cicadas[i].Radius*.01:i==3?.80:.49);T<First){First=T;Target=i;}
            const bool Wall=Target<0 && Left<=Dt;
            if(Target<0 && !Wall){S.Live=S.Age<SteamShot::Life;continue;}
            S.Live=false;
            auto& Hit=B.Strikes[B.Struck++%8];
            Hit.Way=S.Way;Hit.Slot=S.Slot;Hit.Serial=S.Serial;Hit.Target=Target;Hit.Time=B.Time;
            Hit.At=Wall?S.Stop:From+(S.At-From)*First;
            Hit.Normal=Wall?S.Face:SteamShot::Unit(Hit.At-(SI(Was[Target])+(SI(Where(Target))-SI(Was[Target]))*First));
            B.Impact=Cm(Hit.At);
            if(Target>=0 && B.Street)
            {
                // The shot stops in it. It takes the momentum, and an off-centre hit turns it.
                auto& C=B.Cicadas[Target];
                C.Push=Cm(S.Way)*(SteamShot::Load(S.Slot).Mass/CicadaKg);
                const auto Turn=SteamShot::Cross(Hit.Normal,SI(C.Push))*(1/FMath::Max(.02,C.Radius*.01));
                const double Rate=SteamShot::Size(Turn);
                C.Spin=FVector(Turn.X,Turn.Y,Turn.Z)*(Rate>25?25/Rate:1);
            }
            else if(Target<0 && S.Slot==0)Say(BakerVoice::EEvent::Miss);
            if(Target>=0)Hurt(Target,float(SteamShot::Damage(S.Slot,SteamShot::Size(S.Way))),false);
        }
    };
    // Six ampoules or twenty capsules, then a real reload. Changing weapon or drinking takes the left hand away and stops it.
    auto Load=[&](double Seconds)
    {
        B.Load=float(Seconds);
        Say(SteamGun::Kit(B.Weapon).Dry(Seconds)?BakerVoice::EEvent::Dry:BakerVoice::EEvent::Reload);
        if(!Parts() && SteamGun::Kit(B.Weapon).Dry(Seconds))BellSound(*Cue(B.Weapon?TEXT("CapstanDry"):TEXT("LacquerDry"),TEXT("Chamber")));
    };
    if(B.Load>0)
    {
        const auto& Kit=SteamGun::Kit(B.Weapon);
        const float Before=B.Load;
        B.Load=FMath::Max(0.f,B.Load-Dt);
        if(!Parts() && Before>=Kit.ClipSeconds && B.Load<Kit.ClipSeconds)BellSound(*Cue(B.Weapon?TEXT("CapstanReload"):TEXT("LacquerReload"),TEXT("Chamber")));
        if(B.Load==0)(B.Weapon?B.Drum:B.Clip)=Kit.Shots;
    }
    if(const int Next=Picked(Command);Next>=0 && B.Weapon!=Next)
    {
        B.Held=SteamMove::InHand(B.Held,B.Weapon,B.Swap);B.Weapon=Next;
        B.Swap=float((B.Held==Next?0:SteamMove::Drop(B.Held))+SteamMove::Rise(Next));B.Shot=0;B.Load=0;B.Streak=0;
        Say(BakerVoice::EEvent::Draw);
        if(Parts()){}
        else if(SteamGun::Loads(Next))BellSound(*Cue(Next?TEXT("CapstanDraw"):TEXT("LacquerDraw"),TEXT("Chamber")));
        else BellSound(TEXT("Chamber"));
    }
    const bool Loads=SteamGun::Loads(B.Weapon);
    const auto& Kit=SteamGun::Kit(B.Weapon);
    int& Ammo=B.Weapon?B.Drum:B.Clip;
    // Between flights a part-used clip is changed without asking.
    // Asked for while the last shot still locks the gun, or while it is coming up, it is remembered for a moment.
    B.Asked=Command==10?.6f:FMath::Max(0.f,B.Asked-Dt);
    if(Loads && B.Load==0 && Ammo<Kit.Shots && B.Lock==0 && B.Swap==0 && B.Drink==0 && (B.Asked>0 || B.Next>0))
    {
        B.Asked=0;
        Load(Kit.LoadSeconds());
    }
    if(Command==8 || Command==9)
    {
        int& Units=Command==8?B.Flasks:B.Drops;
        float& Stat=Command==8?B.Life:B.Flux;
        float Limit=Command==8 && !B.Practice && Has(TEXT("rigger"))?120:100;
        if(!Units) Hint(TEXT("No doses left"));
        else if(Stat>=Limit) Hint(TEXT("Already full"));
        else if(B.Drink==0)
        {
            --Units; B.Item=Command-8;B.Drink=.62f;B.Load=0;
            BellSound(B.Item?TEXT("ChargeDew"):TEXT("Flask"));
            Stat=FMath::Min(Limit,Stat+(B.Item?65:48));
        }
    }
    bool Shock=false;
    if(Command>=5 && Command<=7 && !B.Cast)
    {
        int K=Command-5;
        if(K==1 && B.Next>0) Hint(TEXT("Wait for the next flight."));
        else if(B.Flux<Cost[K]) Hint(B.Drops?TEXT("Low charge. Take a drop of dew."):TEXT("Wait for charge to recover."));
        else
        {
            B.Power=K;B.Flux-=Cost[K]; B.Cast=.55f;BellSound(Spells[K]);
            if(K==0) B.Freeze=3;
            if(K==1) Shock=true;
            if(K==2)
            {
                B.Dodge=.48f;
                double Dir=FMath::Abs(Momentum.Y)>30?FMath::Sign(Momentum.Y):(Position.Y>0?-1.:1.);
                Position.Y=FMath::Clamp(Position.Y+Dir*159,-240.,240.);
            }
        }
    }
    if(B.Next>0)
    {
        Flight();
        B.Next-=Dt;
        if(B.Next<=0)
        {
            ++B.Wave;B.WaveTime=0;
            if(B.Wave==2) BellSound(TEXT("TrialRise"));
            if(B.Wave==3) BellSound(TEXT("TrialBoss"));
            for(int i=0;i<=B.Wave;i++)
            {
                auto& M=B.Moths[i]; M=FBellMoth();
                M.Health=M.Max=i==3?320:72+16*B.Wave;
                M.At=FVector(-465-26*i,(i-B.Wave*.5)*258,305+(i%2)*66);
                M.Wind=B.Workshop==1?2.54f+1.76f*(i/2)+.19f*(i%2):2.3f+.97f*i;M.Mode=1;
            }
        }
        return;
    }
    if(B.Street)B.Next=0;
    float Step=B.Freeze>0?.045f*Dt:Dt;
    B.WaveTime+=Step;
    B.Focus=-1;
    double Best=1e6;
    float Dist[4]={},Miss[4]={};
    for(int i=0;i<4;i++)
    {
        auto& M=B.Moths[i];
        if(M.Health<=0)continue;
        M.Flash=FMath::Max(0.f,M.Flash-Dt);
        M.Wind-=Step*(B.Workshop==3 && M.Mode==1?1.f+.16f*B.Wave:1.f);
        float Phase=B.WaveTime*1.48f+i*2.1f;
        if(M.Mode==1)
        {
            FVector To(-705-50*FMath::Cos(Phase),(i-B.Wave*.5)*177+103*FMath::Sin(Phase),240+71*FMath::Cos(Phase*1.16f));
            if(B.Workshop==2)
                To=FVector(-695-102*FMath::Cos(Phase),314*FMath::Sin(Phase*.94+i),247+94*FMath::Sin(Phase*1.64));
            M.At=FMath::VInterpTo(M.At,To,Step,2);
            if(M.Wind<=0){M.Mode=2;M.Target=Position;M.Wind=.95f;BellSound(TEXT("MothCall"),&M.At);}
        }
        else if(M.Mode==2)
        {
            M.At.Z+=Step*19;
            if(M.Wind<=0){M.Mode=3;M.Wind=.57f;}
        }
        else if(M.Mode==3)
        {
            M.At=FMath::Lerp(M.At,M.Target+FVector(91,0,9),double(FMath::Min(1.f,Step/FMath::Max(Step,M.Wind+Step))));
            if(M.Wind<=0)
            {
                if(!B.Dodge && (Position-M.Target).Size2D()<107)
                {
                    B.Life=FMath::Max(0.f,B.Life-(i==3?26:15));B.Damage=.34f;
                    BellSound(TEXT("StrikeGlass"),&M.At);
                }
                M.Mode=4;M.Wind=.85f;
            }
        }
        else if(M.Wind<=0){M.Mode=1;M.Wind=2.45f+.34f*i;}
        FVector D=M.At-Position;
        Dist[i]=D.Size();
        double Along=D.Dot(View.Vector());
        Miss[i]=Along>0?(D-View.Vector()*Along).Size():9999;
        if(Miss[i]<(i==3?80:49) && Miss[i]<Best){Best=Miss[i];B.Focus=i;}
        ++Alive;
    }
    // A cicada is small and quick, so the sights take one within a degree or so of the crosshair.
    if(B.Street)
        for(int i=0;i<Many;i++)
        {
            if(!Aloft(i))continue;
            const FVector D=Where(i)-Position;
            const double Along=D.Dot(View.Vector()),Off=(D-View.Vector()*Along).Size();
            if(Along>50 && Off<FMath::Max(B.Cicadas[i].Radius,Along*.022) && Off/Along<Best){Best=Off/Along;B.Focus=i;}
        }
    Flight();
    const bool Ready=Strike && B.Lock==0 && B.Swap==0 && B.Drink==0 && B.Load==0;
    const bool Fire=Ready && (!Loads || Ammo>0);
    // The striker falls on an empty clip, and the hand goes for a new one.
    if(Ready && !Fire)Load(Kit.LoadSeconds()+Kit.ClickSeconds);
    if(Fire)
    {
        B.Lock=Delay[B.Weapon]; B.Shot=B.Lock;
        // One cue for each of the six ampoules, and one for each of the Capstan's five barrels.
        if(Loads)
        {
            const int Used=Kit.Shots-Ammo--;
            B.Baker.Shot(B.Time);++B.Streak;
            if(!B.Weapon && Ammo==1)Say(BakerVoice::EEvent::LastShot);
            if(!Parts())BellSound(*Cue(B.Weapon?Id(TEXT("CapstanShot"),1+Used%5):Id(TEXT("LacquerShot"),1+Used),Acts[0]));
        }
        else BellSound(Acts[B.Weapon]);
        const FVector Ahead=View.Vector();
        if(Loads)
        {
            // From the muzzle to whatever the eye is looking at: a moth near the crosshair, else the wall behind it.
            auto Ray=[&](const SteamShot::V& A,const SteamShot::V& C,SteamShot::V& At,SteamShot::V& Face)
            {
                FVector Spot,Normal;
                if(!ShotWall(Cm(A),Cm(C),Spot,Normal))return false;
                At=SI(Spot);Face={Normal.X,Normal.Y,Normal.Z};return true;
            };
            const auto From=SI(Position);const SteamShot::V Look{Ahead.X,Ahead.Y,Ahead.Z};
            SteamShot::V Spot,Face;
            const bool Lead=B.Street && B.Focus>=0;
            const double Range=Lead?1:B.Focus>=0?(B.Moths[B.Focus].At-Position).Dot(Ahead)*.01:Ray(From,From+Look*150,Spot,Face)?SteamShot::Size(Spot-From):60;
            auto& S=B.Shots[B.Serial%UE_ARRAY_COUNT(B.Shots)];
            S=SteamShot::FShot();S.Slot=B.Weapon;S.Serial=++B.Serial;S.Live=true;
            const SteamShot::V Right=SteamShot::Unit(SteamShot::V{-Look.Y,Look.X,0}),Up=SteamShot::Cross(Look,Right),Out=SteamShot::Muzzle(B.Weapon)*.01;
            S.At=From+Look*Out.Y+Right*Out.X+Up*Out.Z;
            auto Point=From+Look*FMath::Max(Range,.8);
            if(Lead)
            {
                // Ahead of it by as long as the shot takes to get there.
                const auto& C=B.Cicadas[B.Focus];
                Point=SI(C.At);
                for(int K=0;K<3;K++)Point=SI(C.At)+SI(C.Go)*SteamShot::Time(B.Weapon,SteamShot::Size(Point-S.At));
            }
            S.Way=SteamShot::Aim(B.Weapon,S.At,Point);
            SteamShot::Plan(S,Ray);
        }
        else B.Impact=B.Focus<0?Position+Ahead*1030:B.Moths[B.Focus].At;
    }
    for(int i=0;i<4;i++)
    {
        auto& M=B.Moths[i]; if(M.Health<=0)continue;
        float Hit=Shock?61:0;
        if(Fire)
        {
            if(B.Weapon==1 && Miss[i]<68+Dist[i]*.17f) Hit+=Dist[i]<355?96:43;
            if(B.Weapon==2 && Dist[i]<315 && Miss[i]<180) Hit+=124;
            if(B.Weapon==3 && Dist[i]<247) Hit+=183;
        }
        if(Hit>0)Hurt(i,Hit,Shock||Blade(B.Weapon));
    }
    if(B.Street)return;
    if(!Alive && B.Wave<3)
    {
        B.Focus=-1;
        B.Next=1.45f;
        Say(BakerVoice::EEvent::Clear);
    }
    if(B.Life<=0 || (!Alive && B.Wave==3))
    {
        B.Result=B.Life<=0?-1:1;
        if(!bTest) Sound->SetTrial(false);
        BellSound(B.Result==1?TEXT("TrialWin"):TEXT("TrialFall"));
    }
}

void ATidePawn::BellRender(const FVector& At,const FRotator& Angle)
{
    using namespace Chimes;
    auto& B=Bell;
    auto Show=[&](FString Key,bool On,FVector P,FRotator Rot,FVector Scale)
    {
        auto* C=Shapes.FindRef(Key).Get();
        if(!C) return;
        bool Visible=On&&B.Active&&B.Result==0;
        if(C->IsVisible()!=Visible)C->SetVisibility(Visible);
        if(Visible)
        {
            C->SetRelativeLocationAndRotation(P,Rot);
            C->SetRelativeScale3D(Scale);
        }
    };
    for(int i=0;i<4;i++)
    {
        auto& M=B.Moths[i];
        bool On=M.Health>0;
        float Size=(i==3?1.6f:1.f)*(1+M.Flash)*(M.Mode==4?.76f:1);
        FRotator Rot=(M.At-At).Rotation();
        Rot.Roll=FMath::Sin(B.WaveTime*3+i)*11+M.Flash*130;
        Show(Id(TEXT("Warden"),i),On,M.At,Rot,FVector(Size));
        float Flap=FMath::Sin(B.WaveTime*14+i)*44;
        Show(Id(TEXT("WingL"),i),On,M.At,Rot+FRotator(0,0,Flap),FVector(Size));
        Show(Id(TEXT("WingR"),i),On,M.At,Rot-FRotator(0,0,Flap),FVector(Size));
        Show(Id(TEXT("Tell"),i),On && M.Mode==2,M.At-Rot.Vector()*26,Rot+FRotator(0,0,B.Time*170),FVector(Size*(1.12f+M.Wind*1.8f)));
    }
    float Progress=B.Shot/Delay[B.Weapon];
    float Swing=FMath::Sin(UE_PI*Progress);
    float Bob=Prefs[3]?0:FMath::Sin(B.Time*5)*.7f+FMath::Sin(Distance*.034)*.9f;
    bool Hand=Blade(B.Weapon);
    FVector P(41-6*Progress,21+Bob,-13+Bob-17*FMath::Sin(FMath::Min(1.f,B.Swap/.24f)*UE_PI));
    FRotator Pose(4+11*Progress,-13,-8+Bob);
    if(Hand)
    {
        P=FVector(49,26-Swing*37,-22+Bob+Swing*9);
        Pose=FRotator(-25-38*Swing,-6+27*Swing,16-81*Swing);
    }
    FVector HandAt=At+Angle.RotateVector(P);
    FVector Muzzle=HandAt+Angle.RotateVector({30,-7,4});
    const bool Steam=TorridSteamPistol(this,At,Angle,Muzzle);
    const bool Outside=Steam && ThirdPerson::Showing(this);
    if(Outside)
    {
        const auto Out=SteamShot::Muzzle(B.Weapon);
        ThirdPerson::Lead(this,Muzzle-(At+Angle.RotateVector(FVector(Out.Y,Out.X,Out.Z))));
    }
    for(int i=0;i<4;i++) Show(Gear[i],!Steam&&i==(B.Weapon==SteamGun::RotarySlot?0:B.Weapon),HandAt,(Angle.Quaternion()*Pose.Quaternion()).Rotator(),FVector(Hand?.77f:.89f));
    for(int i=0;i<2;++i)
    {
        float U=1-B.Drink/.62f;
        FVector Here=At+Angle.RotateVector(FVector(43-18*U,-20+14*U,-31+26*FMath::Sin(U*UE_PI)));
        Show(i?TEXT("Dew"):TEXT("Tonic"),i==B.Item && B.Drink>0,Here,Angle+FRotator(0,0,-70*U),FVector(.81));
    }
    float Pulse=1-B.Cast/.55f;
    for(int i=0;i<3;i++)
        Show(Arts[i],B.Power==i && B.Cast>0,At+Angle.Vector()*(66+Pulse*252),Angle+FRotator(0,0,Pulse*132),FVector(.12+Pulse*2.1));
    for(int i=0;i<18;i++)
    {
        FVector A,Z;
        bool On=false;
        double Wide=1.35;
        if(i<3 && SteamGun::Loads(B.Weapon))
        {
            // The newest three shots in the air. A streak is as long as the shot flies in 1/120 s, half a frame's blur, and
            // widens with distance by just enough to stay about two pixels across.
            const auto& S=B.Shots[(B.Serial-1-i+2*UE_ARRAY_COUNT(B.Shots))%UE_ARRAY_COUNT(B.Shots)];
            On=S.Live && S.Age>0 && !(S.Slot==SteamGun::RotarySlot && TorridSteamClouds(this,S.Slot)); // a green capsule has its own wake
            const FVector Head(S.At.X*100,S.At.Y*100,S.At.Z*100),Way(S.Way.X,S.Way.Y,S.Way.Z);
            Z=Head;A=Head-Way.GetSafeNormal()*FMath::Min(S.Path*100,Way.Size()*100/120);
            Wide=.13*(1+(Head-At).Size()/150);
            if(Outside && S.Slot==B.Weapon)
            {
                // It flies from the first-person muzzle. Draw it leaving the gun in the character's hand and joining that path.
                const double Flown=S.Path*100;
                A+=ThirdPerson::Aside(this,Flown-(Z-A).Size());
                Z+=ThirdPerson::Aside(this,Flown);
            }
        }
        else if(i<3)
        {
            On=!Hand && B.Shot>Delay[B.Weapon]-.082f && (i==0 || B.Weapon==1);
            A=Muzzle;
            Z=B.Impact+Angle.RotateVector({0,i==1?-89.:i==2?89.:0.,i?20.:0.});
        }
        else
        {
            On=B.Shard>0;
            float T=.46f-B.Shard;
            FVector V=FRotator(47*FMath::Sin(i*5.f),137.5*i,0).Vector()*(175+19*i);
            A=B.Burst+V*T-FVector(0,0,290*T*T);
            Z=A+V*B.Shard*.11;
            if(B.Street)Wide=.45;
        }
        Show(Id(TEXT("Trace"),i),On,A,(Z-A).Rotation(),FVector((Z-A).Size()*.01,Wide,Wide));
    }
    if(FlashLight)
    {
        FlashLight->SetRelativeLocation(B.Shard>.28f?B.Burst:Outside?Muzzle+Angle.Vector()*45:HandAt+Angle.Vector()*65);
        FlashLight->SetLightColor(B.Shard>.28f||B.Weapon%2?FLinearColor(1,.24f,.055f):FLinearColor(.1f,.75f,1));
        // The steady part and the flash of a shot light the gun before the player's own eye. From outside they only paint the sleeve
        // cyan, and the steam at the muzzle shows the shot.
        FlashLight->SetIntensity(B.Active&&!B.Result?(Outside?0:180+2000*Progress*Progress)+1100*B.Cast+1100*B.Shard:0);
    }
}

void ATideHUD::BellHUD()
{
    using namespace Chimes;
    const auto& B=P->Bell;
    const auto Ivory=VeyUI::Paper,Brass=VeyUI::Brass,Glass=VeyUI::Active,Night=VeyUI::Deep;
    const VeyUI::Instrument Trim{*this,Unit};
    const float C=.5f*W,M=.5f*H;
    const FString Trial=B.Workshop==1?TEXT("Counterpoint"):B.Workshop==2?TEXT("The spindle"):
        B.Workshop==3?TEXT("Lost seconds"):B.Street?TEXT("The cicadas"):TEXT("The Ninth Bell");
    if(B.Result || B.Paused)
    {
        const bool Lost=B.Result<0;
        const auto Accent=Lost?FLinearColor(1,.21f,.115f):B.Paused?Brass:Glass;
        const float X=.088f*W;
        // Leave the arena visible behind the swinging bell.
        Trim.Art(1,0,0,W,H,.54f);
        Wash(0,0,W,H,Night,.98f,.15f);
        Trim.Brush(W*.42f,M-105,W*.78f,230,VeyUI::Fade(Lost?VeyUI::Red:VeyUI::Steel,.83f),-23,1);
        Trim.Icon(7,W*.832f,M,H*1.07f,.97f,Lost?26.f:-19.f);
        Trim.Brush(X-87,M-241,555,59,VeyUI::Fade(Accent,.94f),-1);
        const FString StateText=B.Paused?TEXT("INTERMISSION"):Lost?TEXT("DEFEAT"):TEXT("VICTORY");
        Text(StateText+TEXT("      /      ")+Trial.ToUpper(),X,M-226,23,Night,3);
        const FString Heading=B.Paused?Trial:Lost?TEXT("The clock falls silent"):TEXT("The bell rings true");
        float Size=91;
        const float Measure=Text(Heading,0,0,Size,Ivory,2,0,true);
        if(Measure>W*.51f)Size*=W*.51f/Measure;
        Text(Heading,X-4,M-156,Size,Ivory,2);
        Line(X,M-28,X+552,M-28,VeyUI::Fade(Brass,.53f));
        if(B.Street)Text(FString::Printf(TEXT("%d CICADAS DOWN      %d SHOTS"),B.Kills,B.Serial),X,M+5,23,Ivory,3);
        for(int I=0;I<9 && !B.Street;++I)
            Jewel(X+8+I*25+(I/3)*10,M+20,7,I<B.Kills?Accent:VeyUI::Mute,I<B.Kills);
        if(!B.Street)Text(FString::Printf(TEXT("%d OF 9 CLOCK MOTHS BROKEN"),B.Kills),X+280,M+5,23,Ivory,3);
        if(B.Result>0 && !B.Practice)
            Wrap(B.Workshop?TEXT("Return to the workshop to collect your Ninth Bell bonus."):
                TEXT("Return to keep the bell seal and prime the basin pump."),X,M+66,664,27,Ivory,2);
        const FString Action=B.Paused?(P->bPad?TEXT("MENU     RESUME"):TEXT("ESC     RESUME")):
            Lost?(P->bPad?TEXT("A     RETRY"):TEXT("ENTER     RETRY")):
            P->bPad?TEXT("A     RETURN"):TEXT("ENTER     RETURN");
        Trim.Brush(X-56,M+173,338,74,Ivory,-2,1);
        Text(Action,X+109,M+194,25,Night,3,.5f);
        if(B.Paused || Lost)Text(P->bPad?TEXT("VIEW     LEAVE"):TEXT("V     LEAVE"),X+304,M+194,25,Ivory,3);
        return;
    }
    Wash(0,0,W,161,Night,.69f,0,true);
    Wash(0,H-180,W,180,Night,0,.94f,true);
    if(B.Damage>0)Wash(0,0,W,H,FLinearColor(1,.055f,.014f),.96f*B.Damage,0,true);
    if(B.Freeze>0)Wash(0,0,W,H,Glass,.17f,0,true);

    // Two opposed scales share one pivot. The syringe counts stay beside their respective reserves.
    const float DX=109,DY=103;
    constexpr int Rad=67;
    if(!B.Street)Trim.Brush(-90,25,557,148,VeyUI::Fade(Night,.94f),-2,1);
    // A spun brass bezel and a recessed enamel face. Keep marks in logical pixels.
    const auto InkBlack=FLinearColor(.004f,.008f,.011f),Bronze=FLinearColor(.23f,.10f,.036f);
    const auto Glint=FLinearColor(.98f,.81f,.45f),Scarlet=FLinearColor(.97f,.085f,.032f);
    auto Bearing=[](float Degrees)
    {
        const float Radians=FMath::DegreesToRadians(Degrees);
        return FVector2f(FMath::Cos(Radians),FMath::Sin(Radians));
    };
    auto Spoke=[&](float Degrees,float Start,float Finish,FLinearColor Tint,float Weight)
    {
        const auto A=Bearing(Degrees);
        Line(DX+A.X*Start,DY+A.Y*Start,DX+A.X*Finish,DY+A.Y*Finish,Tint,Weight);
    };
    auto Arc=[&](float Radius,float Start,float Finish,FLinearColor Tint,float Weight)
    {
        if(Finish<=Start)return;
        const int Segments=FMath::Max(2,FMath::CeilToInt((Finish-Start)*Radius/295.f));
        auto A=Bearing(Start);
        for(int I=1;I<=Segments;++I)
        {
            const auto D=Bearing(Start+(Finish-Start)*I/Segments);
            Line(DX+A.X*Radius,DY+A.Y*Radius,DX+D.X*Radius,DY+D.Y*Radius,Tint,Weight);
            A=D;
        }
    };
    if(!B.Street)
    {
    // Each horizontal strip is a different shade of enamel under the glass.
    for(int I=-Rad;I<=Rad;++I)
    {
        const float Extent=FMath::Sqrt(float(Rad*Rad-I*I));
        const float T=(Rad-I)/float(2*Rad);
        Rect(DX-Extent,DY+I,2*Extent,1.2f,InkBlack+(VeyUI::Steel-InkBlack)*(T*T*.82f));
    }
    Arc(Rad,0,360,InkBlack,11);
    Arc(Rad,0,360,Bronze,7);
    Arc(Rad+2,178,356,VeyUI::Brass,2);
    Arc(Rad+2,203,276,Glint,2);
    Arc(Rad-2,8,145,VeyUI::Brass,2);
    Arc(Rad-5,0,360,InkBlack,3);
    Arc(Rad-6,0,360,VeyUI::Fade(Glint,.52f),1);
    for(float Angle:{47.f,137.f,227.f,317.f})
    {
        Spoke(Angle,Rad-3,Rad+3,InkBlack,7);
        Spoke(Angle,Rad-2,Rad+2,VeyUI::Brass,5);
        Spoke(Angle,Rad-2,Rad+2,Bronze,1);
    }
    const float MaxLife=(P->Has(TEXT("rigger"))&&!B.Practice?120.f:100.f)+
        (!B.Practice && !B.Workshop && P->Has(TEXT("chime3"))?15.f:0.f);
    const float Life=FMath::Clamp(B.Life/MaxLife,0.f,1.f);
    const float Charge=FMath::Clamp(B.Flux*.01f,0.f,1.f);
    for(int K=0;K<2;++K)
    {
        const float Start=K?5.f:185.f;
        const float Level=K?Charge:Life;
        const auto Colour=K?Glass:Scarlet;
        Arc(49,Start,Start+170,InkBlack,15);
        Arc(49,Start,Start+170*Level,Colour,10);
        Arc(52,Start,Start+170*Level,VeyUI::Fade(Ivory,.54f),1.7f);
        for(int I=0;I<=20;++I)Spoke(Start+8.5f*I,I%5?55:52,59,I%5?Brass:Ivory,I%5?1:2);
        Spoke(Start+170*Level,38,57,Ivory,3);
    }
    Trim.Icon(8,DX,DY,79);
    Line(182,100,365,100,VeyUI::Fade(Brass,.51f));
    Text(FString::Printf(TEXT("%.0f"),B.Life),188,50,39,Ivory,3);
    Text(FString::Printf(TEXT("%.0f"),B.Flux),188,103,39,Ivory,3);
    Text(TEXT("VITALITY"),255,48,20,Ivory,3);
    Text(TEXT("CHARGE"),255,103,20,Glass,3);
    Text(FString::Printf(TEXT("%s   Tonic  %d"),P->bPad?TEXT("Down"):TEXT("H"),B.Flasks),255,73,17,Brass);
    Text(FString::Printf(TEXT("%s   Dew  %d"),P->bPad?TEXT("Up"):TEXT("G"),B.Drops),255,128,17,Brass);
    }
    Trim.Brush(W-390,18,461,118,VeyUI::Fade(Night,.85f),2,1);
    Trim.Icon(7,W-76,79,95,1,-14);
    Text(Trial,W-132,34,34,Ivory,2,1);
    if(B.Street)Text(FString::Printf(TEXT("%d DOWN     %d SHOTS"),B.Kills,B.Serial),W-133,82,21,Brass,3,1);
    else Text(FString::Printf(TEXT("FLIGHT  %d / 3     %d OF 9"),FMath::Max(1,B.Wave),B.Kills),W-133,82,21,Brass,3,1);
    if(B.HintTime>0)
    {
        Trim.Brush(C-351,20,702,66,VeyUI::Fade(Night,.82f),-1);
        Text(B.Hint,C,36,24,Ivory,2,.5f);
    }
    bool Danger=false;
    for(const auto& T:B.Moths)
    {
        if(T.Health<=0)continue;
        const bool Rush=T.Mode==2||T.Mode==3;
        Danger|=Rush;
        FVector2D Pt;
        if(!PlayerOwner->ProjectWorldLocationToScreen(T.At,Pt,true))continue;
        Pt/=Unit;
        if(Pt.X<49||Pt.X>W-49||Pt.Y<131||Pt.Y>H-119)continue;
        const float X=Pt.X,Y=Pt.Y-53;
        Line(X-37,Y,X+37,Y,InkBlack,8);
        Line(X-35,Y,X-35+70*T.Health/T.Max,Y,T.Flash>0?Ivory:Rush?Scarlet:Brass,4);
        for(int S:{-1,1})Jewel(X+40*S,Y,3,Rush?Scarlet:Glint,true);
    }
    if(Danger)
    {
        Trim.Brush(C-128,M+74,256,54,VeyUI::Red,-1);
        Text(P->bPad?TEXT("A    SLIP"):TEXT("SPACE    SLIP"),C,M+85,25,Ivory,3,.5f);
    }
    VeySight::FInput Aim;
    Aim.Focus=B.Focus>=0;
    // The guns take aim by angle alone. A shot stops at the first wall, so look for one before the sight promises a hit.
    if(B.Street && B.Focus>=0)
    {
        static uint64 Looked=0;static int32 Mark=-1;static bool Hidden=false;
        if(Mark!=B.Focus || GFrameCounter>=Looked+4)
        {
            FVector Spot,Face;
            Looked=GFrameCounter;Mark=B.Focus;Hidden=P->ShotWall(P->Position,B.Cicadas[Mark].At,Spot,Face);
        }
        // On the roost a cicada is life size and cannot be made out from the street. It can be hit, but the sight does not point it out.
        Aim.Focus=!Hidden && !B.Cicadas[B.Focus].Rests;
    }
    Aim.Held=B.Weapon==SteamGun::RotarySlot?VeySight::EHeld::Capstan:B.Weapon<2?VeySight::EHeld::Lacquer:VeySight::EHeld::Blade;
    if(SteamGun::Loads(B.Weapon))
    {
        const auto& Kit=SteamGun::Kit(B.Weapon);
        Aim.Ammo=double(B.Weapon?B.Drum:B.Clip)/Kit.Shots;
        Aim.Reload=B.Load>0&&!Kit.Dry(B.Load)?FMath::Max(0.,1-B.Load/Kit.LoadSeconds()):-1;
        Aim.Dry=Kit.Dry(B.Load)?1:0; // the wait between an empty trigger and the reload
    }
    Aim.Shot=B.Shot;Aim.Hit=B.Hit;Aim.Kills=B.Kills;
    VeySight::Show(Canvas,PlayerOwner,Unit,C,M,Aim);
    Text(Names[B.Weapon],W-54,H-123,41,Ivory,2,1);
    for(int K=0;K<5;++K)if(!B.Street || SteamGun::Loads(K))Jewel(W-57-(4-K)*(B.Street?5:19),H-64,5,B.Weapon==K?Glass:Brass,B.Weapon==K);
    const bool Loads=SteamGun::Loads(B.Weapon);
    if(Loads)
    {
        // One mark for each ampoule or capsule.
        const auto& Kit=SteamGun::Kit(B.Weapon);
        const float Pitch=B.Weapon?9:14;
        for(int K=0;K<Kit.Shots;++K)
        {
            const bool Full=K<SteamGun::Marks(Kit,B.Load,B.Weapon?B.Drum:B.Clip);
            const float X=W-160-Pitch*(Kit.Shots-K);
            Rect(X,Full?H-67:H-63,Pitch-4,Full?6:2,Full?(B.Weapon?FLinearColor(.25f,1,.30f):Glass):VeyUI::Mute); // a spent one leaves a thin foot; a thick Line closes the gaps
        }
    }
    Text(P->bPad?(B.Street?TEXT("Y   CYCLE     RT   FIRE     X   RELOAD     VIEW   LEAVE"):Loads?TEXT("Y   CYCLE     RT   FIRE     RB   RELOAD"):TEXT("Y   CYCLE     RT   ATTACK")):B.Street?TEXT("1  5   SWITCH      LMB   FIRE      R   RELOAD      V   LEAVE"):Loads?TEXT("1 - 5   SWITCH      LMB   FIRE      R   RELOAD"):TEXT("1 - 5   SWITCH      LMB   ATTACK"),W-53,H-48,20,Ivory,3,1);
    if(B.Freeze>0)
    {
        Trim.Brush(C-178,H-132,356,67,Night,-2);
        Text(TEXT("TIME HELD"),C,H-119,28,Glass,3,.5f);
        Line(C-90,H-77,C-90+60*B.Freeze,H-77,Glass,3);
    }
    else if(!B.Street)
    {
        for(int K=0;K<3;++K)
        {
            const TCHAR* Keys[]={TEXT("F"),TEXT("RMB"),TEXT("SPACE")};
            const TCHAR* Pad[]={TEXT("X"),TEXT("LT"),TEXT("A")};
            const auto Colour=B.Flux>=Cost[K]?Glass:VeyUI::Mute;
            const float X=C+(K-1)*180;
            Jewel(X,H-99,5,Colour,B.Flux>=Cost[K]);
            Text(FString::Printf(TEXT("%s   %s   %.0f"),P->bPad?Pad[K]:Keys[K],Arts[K],Cost[K]).ToUpper(),X,H-83,21,Ivory,3,.5f);
        }
    }
    Text(P->bPad?TEXT("MENU   PAUSE"):TEXT("ESC   PAUSE"),46,H-49,20,Brass,3);
}

// The captured demo steers the actual pawn, never changes enemy health.
void ATidePawn::BellDemo(int Step)
{
    float T=(Step-FMath::Clamp(Step-69,0,37)*.83f)/24.f;
    Position.Y=98*FMath::Sin(T*1.68f);
    Position.X=-1310+140*FMath::Sin(T*.81f);
    int Target=-1;
    for(int I=0;I<4;I++)
        if(Bell.Moths[I].Health>0 && (Target<0||Bell.Moths[I].Mode>Bell.Moths[Target].Mode))Target=I;
    if(Target>=0)View=FMath::RInterpTo(View,(Bell.Moths[Target].At-Position).Rotation(),1.f/24,11);
    int Cmd=Step==61?3:Step==116?2:Step==177?6:Step==194?5:Step==212?9:Step==222?1:Step==248?7:0;
    bool Strike=(Step>23 && Step<=31)||(Step>=102 && Step<110)||(Step>=122 && Step<155)||Step>218;
    BellStep(1.f/24,Cmd,Strike);
}

void ATidePawn::BellTest()
{
    if(InputStep==0)
    {
        const FVector HomeAt=Position;
        const FRotator HomeView=View;
        Act(Options.Num()-2);
        bool Entry=Bell.Active && Bell.Practice;
        BellStep(.03f,6,false);
        bool NoTarget=Bell.Flux==100 && Bell.Cast==0;
        for(int i=0;i<2700 && !Bell.Result;i++) BellStep(.025f,0,false);
        bool Fall=Bell.Result<0;
        StartBell(true);
        bool Retry=Bell.Active && !Bell.Result && Bell.Life==100 && Bell.Kills==0;
        Bell.Life=35;Bell.Flux=10;
        BellStep(.03f,8,false);
        BellStep(.03f,9,false);
        bool Heal=Bell.Flasks==1 && Bell.Life==83 && Bell.Drops==2;
        for(int i=0;i<25;i++) BellStep(.03f,0,false);
        BellStep(.03f,9,false);
        bool Dew=Bell.Drops==1 && Bell.Flux>65;

        Bell.Flux=100;
        const float BeforeWind=Bell.Moths[0].Wind;
        BellStep(.03f,5,false);
        bool Still=Bell.Freeze>0 && Bell.Flux==60 && Bell.Moths[0].Wind<BeforeWind &&
            Bell.Moths[0].Wind>BeforeWind-.003f;
        const float Held=Bell.Freeze;
        Bell.Paused=true;
        for(int i=0;i<120;i++) BellStep(.03f,2,true);
        bool PauseOK=Bell.Freeze==Held && Bell.Flux==60 && Bell.Weapon==0 &&
            Bell.Moths[0].Health==88;
        Bell.Paused=false;
        for(int i=0;i<24;i++) BellStep(.03f,0,false);
        Bell.Flux=100;
        BellStep(.03f,6,false);
        bool Toll=Bell.Flux==45 && Bell.Moths[0].Health==27 && Bell.Moths[1].Health==27;
        for(int i=0;i<24;i++) BellStep(.03f,0,false);
        Bell.Flux=100;
        const double BeforeSlip=Position.Y;
        BellStep(.03f,7,false);
        bool Slip=Bell.Flux==84 && Bell.Dodge>0 && FMath::Abs(Position.Y-BeforeSlip)>150;
        bool Gear=true;
        for(int i=0;i<Chimes::Kinds;i++)
        {
            BellStep(.03f,Chimes::Pick(i),false);
            Gear&=Bell.Weapon==i;
        }
        BellRender(Position,View);
        auto VisibleKit=[this]()
        {
            int Count=0;
            for(const auto& Item:Shapes)
                if(Item.Value && Item.Value->ComponentHasTag(TEXT("NinthBell")) && Item.Value->IsVisible())
                    ++Count;
            return Count;
        };
        bool Clean=VisibleKit()>0;
        LeaveBell();
        UpdateVault(.03f);
        Clean=Clean && VisibleKit()==0 && State==EPage::Title && !Bell.Active &&
            Position.Equals(HomeAt) && View.Equals(HomeView) && !Has(TEXT("ninth"));
        Marks.Add(TEXT("medic"));StartBell(false);
        bool Bonus=Bell.Flasks==3;
        for(int i=0;i<2000 && !Bell.Result;i++)
        {
            for(auto& M:Bell.Moths) if(M.Health>0){View=(M.At-Position).Rotation();break;}
            BellStep(.033f,1,true);
        }
        bool Win=Bell.Result==1&&Bell.Kills==9;
        LeaveBell();
        bool Reward=Has(TEXT("ninth")) && Has(TEXT("primed")) && !bSaveError;
        Marks.Reset();
        Resume();
        Reward=Reward && !bSaveError && Has(TEXT("ninth")) && Has(TEXT("primed")) &&
            Has(TEXT("medic")) && State==EPage::Walk && Position.Equals(HomeAt) && View.Equals(HomeView);
        bool Pass=Entry && Fall && Retry && Heal && Dew && Gear && Win && Reward && Bonus &&
            NoTarget && Still && PauseOK && Toll && Slip && Clean;
        UE_LOG(LogTemp,Display,TEXT("TORRID BELL %s defeat=%d heal=%d dew=%d gear=%d win=%d seal=%d entry=%d retry=%d bonus=%d noTarget=%d still=%d pause=%d toll=%d slip=%d cleanup=%d"),
            Pass?TEXT("PASS"):TEXT("FAIL"),Fall,Heal,Dew,Gear,Win,Reward,Entry,Retry,Bonus,
            NoTarget,Still,PauseOK,Toll,Slip,Clean);
        InputStep=1;
        // The guns are filmed in the city streets. -Court films them in the old square.
        const bool Square=!FParse::Param(FCommandLine::Get(),TEXT("LacquerShots")) || FParse::Param(FCommandLine::Get(),TEXT("Court"));
        if(Square || !StartGuns())StartBell(true);
    }
    if(FParse::Param(FCommandLine::Get(),TEXT("LacquerShots")))
    {
        // One gun alone, one saved picture a frame at 60 steps a second: hold, four shots, an early reload, hold.
        // With -Capstan it is one shot, then the trigger held for six.
        static const bool Drum=FParse::Param(FCommandLine::Get(),TEXT("Capstan"));
        // -ViewFov=0 to 6 as in ViewFilm.inl: the player's own setting, 67 to 91 degrees.
        static int32 FilmLens=-1;
        if(FilmLens<0 && FParse::Value(FCommandLine::Get(),TEXT("ViewFov="),FilmLens))Prefs[1]=FilmLens=FMath::Clamp(FilmLens,0,6);
        if(Bell.Street && InputStep==1)
        {
            // Let the street stream in, then wait until the flock is halfway to the player. Its first ones are about 3 m away at the first shot, and turn back half a second later.
            static int Warm=0;
            const double Out=StreetGuns(1.f/60);
            BellStep(1.f/60,Warm==0&&Drum?Chimes::Pick(SteamGun::RotarySlot):0,false);
            if(++Warm<240 || Out<3.4 || Out>3.5)
            {
                if(Warm<2400)return;
                UE_LOG(LogTemp,Error,TEXT("TORRID LACQUER SHOTS no flock came out"));
            }
        }
        // -GunTape: the same steps against the wall clock, to write down the game's own sound instead of pictures.
        static const bool Taped=FParse::Param(FCommandLine::Get(),TEXT("GunTape"));
        if(Taped)
        {
            auto& Tape=FGunTape::Only_();
            if(!Tape){Tape=MakeShared<FGunTape,ESPMode::ThreadSafe>();Tape->Begin(GetWorld()->GetAudioDeviceRaw());}
            if(!Tape->Due(InputStep-1))return;
        }
#if !UE_BUILD_SHIPPING
        // -DownShots: stop the film once the first four have settled, and look at each of them.
        static const bool Low=FParse::Param(FCommandLine::Get(),TEXT("DownShots"));
        if(Low && InputStep-1==225)
        {
            static int Look=0;
            if(ShowFallen(Look))
            {
                if(Look%30==26)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("Screenshots/Fallen%d.png"),Look/30),false,false);
                ++Look;return;
            }
            FPlatformMisc::RequestExit(false);return;
        }
#endif
        const int Step=InputStep++-1;
#if !UE_BUILD_SHIPPING
        // -StrideShots: walk, run, then fire at the roost and at a cicada that rests on it, and reload with shots left.
        static const bool Striding=FParse::Param(FCommandLine::Get(),TEXT("StrideShots"));
        if(Striding && Bell.Street && Step<640)
        {
            FRotator Sight=View;
            const bool Pull=StrideGuns(Step,Sight);
            Sight=FMath::RInterpTo(View,Sight,1.f/60,11.f);
            StreetGuns(1.f/60,&Sight);
            BellStep(1.f/60,Step==0&&Drum?Chimes::Pick(SteamGun::RotarySlot):Step==480?10:0,Pull);
            if(!Taped)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("Screenshots/Lacquer/%03d.jpg"),Step),true,false);
            return;
        }
#endif
        if(Step<(Bell.Street?(Drum?640:570):300))
        {
            // -BareShots leaves the interface out, to see the arms behind it.
            static const bool Bare=FParse::Param(FCommandLine::Get(),TEXT("BareShots"));
            if(auto* PC=Cast<APlayerController>(GetController());Bare && PC && PC->GetHUD())PC->GetHUD()->bShowHUD=false;
            // Follow the nearest moth, so that the shots land where they can be seen.
            FRotator Want(2,0,0);double Nearest=1.e9;
            for(const auto& M:Bell.Moths)
                if(const double Away=(M.At-Position).Size();M.Health>0 && Away<Nearest){Nearest=Away;Want=(M.At-Position).Rotation();}
            if(Bell.Street)
            {
                // Follow the closest cicada in front, a little ahead of it, as a player does, and stay with it until it is down, gone past or farther off than 12 m. Beyond that it is a speck, so look for a closer one, also overhead.
                static int Prey=-1;
                auto Front=[&](int I){return ((Bell.Cicadas[I].At-Position).GetSafeNormal()|View.Vector());};
                if(Prey>=0 && !(Bell.Cicadas[Prey].Up && Front(Prey)>.60 && (Bell.Cicadas[Prey].At-Position).Size()>250 && (Bell.Cicadas[Prey].At-Position).Size()<1200))Prey=-1;
                double Close=1.e9;
                if(Prey<0)for(int I=0;I<int(UE_ARRAY_COUNT(Bell.Cicadas));++I)
                    if(const double Off=(Bell.Cicadas[I].At-Position).Size();Bell.Cicadas[I].Up && Off>350 && Off<Close && Front(I)>.70){Close=Off;Prey=I;}
                FRotator Sight=View;
                if(Prey>=0)
                {
                    const auto& C=Bell.Cicadas[Prey];
                    const FVector To=C.At-Position;
                    Sight=(To+C.Go*(To.Size()/16600+.09)).Rotation();
                }
                Sight=FMath::RInterpTo(View,Sight,1.f/60,11.f);
                // -GunWalk plays the keys as well: a step ahead, a sidestep during the reload, back again while firing, then a run.
                static const bool Walks=FParse::Param(FCommandLine::Get(),TEXT("GunWalk"));
                if(auto* Keys=Cast<APlayerController>(GetController());Walks && Keys)
                {
                    struct FCue{FKey Key;int Down,Up;};
                    static const TArray<FCue> Cues={{EKeys::W,20,75},{EKeys::D,120,225},{EKeys::A,265,400},{EKeys::W,400,450},{EKeys::S,470,560},{EKeys::LeftShift,470,560}};
                    for(const auto& Cue:Cues)
                        if(Step==Cue.Down || Step==Cue.Up)
                            Keys->InputKey(FInputKeyEventArgs::CreateSimulated(Cue.Key,Step==Cue.Down?IE_Pressed:IE_Released,Step==Cue.Down?1.f:0.f));
                    BoroughWalk(Keys,1.f/60);
                }
                StreetGuns(1.f/60,&Sight);
            }
            else View=Step?FMath::RInterpTo(View,Want,1.f/60,9.f):FRotator(2,0,0);
            // In the street there is time for a second burst after the reload. The Capstan first fires until its hopper is nearly empty, so that the refill can be seen.
            const bool Again=Bell.Street && (Drum?Step>400&&Step<500:Step>=250&&Step<325&&(Step-250)%15==0);
            // It ends by putting this gun away and drawing the other.
            const int Command=Step==0&&Drum?Chimes::Pick(SteamGun::RotarySlot):Step==(Drum?(Bell.Street?236:134):110)?10:Bell.Street&&Step==(Drum?520:450)?Chimes::Pick(Drum?0:SteamGun::RotarySlot):0;
            // Baker speaks by chance, but the balance of the mix is measured against him, so a tape always has a line.
            if(Taped && Command==10)Bell.Baker.Order(Drum,Bell.Time);
            BellStep(1.f/60,Command,(Drum?Step==40||(Step>62&&Step<(Bell.Street?222:120)):Step>=40&&Step<100&&(Step-40)%15==0)||Again);
            // -JpgFrames: a tenth of the disk space, at the engine's default quality of 85. The other film tools look for PNG.
            static const TCHAR* Kind=FParse::Param(FCommandLine::Get(),TEXT("JpgFrames"))?TEXT("jpg"):TEXT("png");
            if(!Taped)FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/FString::Printf(TEXT("Screenshots/Lacquer/%03d.%s"),Step,Kind),true,false);
            return;
        }
        if(Taped)FGunTape::Only_()->End(GetWorld()->GetAudioDeviceRaw());
        UE_LOG(LogTemp,Display,TEXT("TORRID LACQUER SHOTS clip=%d drum=%d load=%.2f street=%d shots=%d down=%d"),Bell.Clip,Bell.Drum,Bell.Load,int(Bell.Street),Bell.Serial,Bell.Kills);
        bShotDone=true;InputTime=Clock;
        return;
    }
    if(InputStep<=120){BellDemo(InputStep-1);InputStep++;return;}
    if(InputStep++<133)return;
    FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Screenshots/Bell.png"),true,false);
    bShotDone=true;InputTime=Clock;
}
