#include "Tide.h"
#include "TideAudio.h"
#include "ProceduralMeshComponent.h"

namespace HarbourDrive
{
    const FVector Origin(35000.,24000.,0.);
    int District(const FVector& At)
    {
        return (At.Y>24000?1:0)+(At.X>36700?0:At.X>33300?2:4);
    }
    bool Navigable(double X,double Y,double Clearance,bool Boat)
    {
        X=FMath::Abs(X);Y=FMath::Abs(Y);
        if(Boat)
        {
            // A launch passes under all seven spans. Both side cuts end at the road.
            if(Y>4510-Clearance || X>5520-Clearance)return false;
            return Y<=494-Clearance || FMath::Abs(X-1700)<=295-Clearance;
        }
        if(X>5520-Clearance || Y>5280-Clearance)return false;
        // Twelve avenues. The tangent circle sweeps the steps between intersections.
        bool NorthSouth=FMath::Abs(Y-2600)<=219-Clearance;
        bool EastWest=FMath::Min(X,FMath::Abs(X-3400))<=215-Clearance;
        return EastWest || NorthSouth || X>4787+Clearance || Y>4545+Clearance;
    }
}
bool ATidePawn::RouteClear(const FVector& Where,double Bearing,bool PeopleToo) const
{
    const bool Boat=Sailing();
    const FVector Dir=FRotator(0,Bearing,0).Vector();
    const int Parts=Boat?6:3;
    for(int I=-Parts;I<=Parts;I++)
    {
        const FVector P=Where+Dir*(I*(Boat?61.:47.));
        const FVector Q=P-HarbourDrive::Origin;
        const double Radius=Boat?(FMath::Abs(I)>=5?72.:139.):115.;
        if(!HarbourDrive::Navigable(Q.X,Q.Y,Radius,Boat))return false;
        if(Boat && FMath::Abs(Q.X-1700.)<300. && FMath::Abs(Q.Y)>3580.-Radius)return false;
        if(Boat && Q.X<-1400. && FMath::Abs(Q.X+1700.)<300. && Q.Y<-3580.+Radius)return false;
        if(!Boat && PeopleToo)for(auto& Foot:StreetFeet)
            if((Foot-P).SizeSquared2D()<FMath::Square(153.) && (Foot-P).SizeSquared2D()<(Foot-(Position+Dir*(47.*I))).SizeSquared2D())return false;
    }
    return true;
}

void ATidePawn::Board(int32 Id)
{
    if(!Islands() || Id<0 || Id>=9)return;
    const int N=HarbourDrive::District(Position);
    Embarked=N;Vehicle=Id;DriveSpeed=Steering=SteerLook=EnginePulse=0;
    bBonnet=false;bCamera=false;Focus=INDEX_NONE;
    Quiet=0;Echo=0;Momentum=FVector2D::ZeroVector;
    // The selected district dispatches its own cab or its paired canal launch.
    const double Side=N%2?1.:-1.;
    if(Sailing())Position=FVector(35000+3400*(1-N/2)+(N>=4?747.:-747.),24000+Side*191.,-324);
    else Position=FVector(35000+3400*(1-N/2),24000+Side*4908.,3.);
    View=FRotator(0,N<2?180.:0.,0);
    if(Driving() && N/2==1)View.Yaw=Side<0?0.:180.;
    Notification=Sailing()?TEXT("Canal licence     /     Moor by another island for a fare"):TEXT("Steam cab     /     Complete a trip to another district");
    NotifyTime=6;Tip=10;
    ShowFleet();
    FleetSound(true);
    Checkpoint();
}

void ATidePawn::Park()
{
    if(Vehicle<0 || !Islands())return;
    const int Destination=HarbourDrive::District(Position);
    const bool Boat=Sailing();
    const double Side=Destination%2?1.:-1.;
    // Find a clear verge on the destination square, always on the player's bank.
    const FVector Centre=Pier(Destination)+FVector(0,0,167);
    FVector Point=Centre;
    double Best=1.e30;
    for(int Axis=0;Axis<2;Axis++)for(int I=-17;I<=17;I++)
    {
        const FVector Try=Centre+(Axis==0?FVector(0,I*101.,0):FVector(I*68.,0,0));
        if(!StreetMove(FVector2D(Centre),FVector2D(Try)).Equals(FVector2D(Try),.01))continue;
        bool Clear=true;
        for(const auto& Foot:StreetFeet)if((Foot-Try).SizeSquared2D()<8100.){Clear=false;break;}
        if(!Clear)continue;
        const double D=(Try-Position).SizeSquared2D();
        if(D<Best){Point=Try;Best=D;}
    }
    View=(Centre-Point).Size2D()<40?FRotator(0,-90.*Side,0):(Centre-Point).Rotation();
    Position=Point;Momentum=FVector2D::ZeroVector;
    const FString Pay=FString(Boat?TEXT("boatfare"):TEXT("cabfare"))+FString::FromInt(Destination);
    const bool Earn=Destination!=Embarked && !Has(Pay);
    if(Earn)Marks.Add(Pay);
    Vehicle=Embarked=INDEX_NONE;DriveSpeed=Steering=EnginePulse=SteerLook=0;
    Focus=INDEX_NONE;Tip=9;NotifyTime=5;
    Notification=IslandName(Destination)+(Earn?TEXT("    /    First delivery    +1 copper"):Boat?TEXT("    /    Moored"):TEXT("    /    Parked"));
    IslandTraffic();StreetJournal();Checkpoint();Sound->Cue(Earn?TEXT("Chime"):TEXT("Lift"));
}

void ATidePawn::Pilot(float Dt,float Throttle,float Helm,bool Brake)
{
    if(Vehicle<0 || !Islands() || State!=EPage::Walk)return;
    const bool Boat=Sailing();
    const float Top=Boat?(Has(TEXT("stock22"))?875.f:685.f):(Has(TEXT("stock13"))?1280.f:1020.f);
    const float Stop=Boat?345.f:(Has(TEXT("stock3"))?1090.f:760.f);
    const float Push=Boat?168.f:Has(TEXT("crowkit"))?517.f:375.f;
    const float Command=Brake?0:Throttle*(Throttle<0?.52f:1.f)*Top;
    const float Rate=Brake?Stop:Throttle*DriveSpeed<0?Stop*.78f:Throttle==0?(Boat?57.f:119.f):Push;
    DriveSpeed=FMath::FInterpConstantTo(DriveSpeed,Command,Dt,Rate);
    Steering=FMath::FInterpTo(Steering,Helm,Dt,Boat?4.4f:9.5f);
    const float Rudder=Boat?(54.f+8*Has(TEXT("stock12"))+10*Has(TEXT("houndkit"))):104.f;
    const double RateYaw=Rudder*Steering*(Boat?.56+.44*FMath::Min(1.f,FMath::Abs(DriveSpeed)/345.f):
        FMath::Clamp(FMath::Abs(DriveSpeed)/309.f,0.f,1.f))*(DriveSpeed<0?-1:1);
    const int N=FMath::Max(1,FMath::CeilToInt(FMath::Abs(DriveSpeed)*Dt/9.f));
    bool Stalled=false;
    for(int Step=0;Step<N;++Step)
    {
        const double Bearing=FRotator::NormalizeAxis(View.Yaw+RateYaw*Dt/N);
        const FVector Candidate=Position+FRotator(0,Bearing,0).Vector()*(DriveSpeed*Dt/N);
        if(RouteClear(Candidate,Bearing,true)){Position=Candidate;View.Yaw=Bearing;}
        else
        {
            // Keep steering available against a curb, even when the wheels are stopped.
            if(RouteClear(Position,Bearing,false))View.Yaw=Bearing;
            Stalled=FMath::Abs(DriveSpeed)>1;DriveSpeed=0;break;
        }
    }
    if(Stalled && NotifyTime<.3f){Notification=Boat?TEXT("Shallow water   /   Reverse and turn"):TEXT("Way blocked   /   Brake or reverse");NotifyTime=1.7f;}
    ShowFleet();
    if((EnginePulse-=Dt)<=0 && FMath::Abs(DriveSpeed)>12.f)
    {
        FleetSound(false);
        EnginePulse=(Boat?.58f:.43f)-.23f*FMath::Clamp(FMath::Abs(DriveSpeed)/Top,0.f,1.f);
    }
}

void ATidePawn::FleetSound(bool bHorn)
{
    const bool Boat=Sailing();
    const FString Key=Boat?FString::Printf(TEXT("WdsBoat%d"),Vehicle-6):FString::Printf(TEXT("WdsCab%d"),Vehicle);
    const TCHAR* Clip=bHorn?(Boat?TEXT("PortHorn"):TEXT("PortWhistle")):(Boat?TEXT("PortPaddle"):TEXT("PortPiston"));
    const FVector Local=bHorn?FVector(110,0,194):Boat?FVector(-190,0,43):FVector(-110,0,90);
    Sound->CueOn(Clip,Shapes.FindRef(Key).Get(),Local);
}

void ATidePawn::ShowFleet()
{
    // Off-duty drivers pull into the six lay-bys. Other launches tie up at the locks.
    for(int I=Driving()?0:6;I<(Driving()?6:9);++I)
    {
        const FString Name=I<6?FString::Printf(TEXT("WdsCab%d"),I):FString::Printf(TEXT("WdsBoat%d"),I-6);
        auto* Mesh=Shapes.FindRef(Name).Get();if(!Mesh)continue;
        const double Sign=I%2?1.:-1.;
        if(Vehicle==I)
        {
            const double Bob=Sailing()?4.*FMath::Sin(Clock*1.66):.55*FMath::Sin(Clock*21.)*DriveSpeed*.001;
            Mesh->SetRelativeLocationAndRotation(Position+FVector(0,0,Bob),FRotator(Sailing()?1.2*FMath::Sin(Clock*1.43):0,View.Yaw,
                FMath::Clamp(Steering*DriveSpeed*(Sailing()?.006:.002),-4.,4.)));
        }
        else if(I<6)Mesh->SetRelativeLocationAndRotation(FVector(35000+3400*(1-I/2),24000+Sign*5450.,3),FRotator(0,Sign>0?0.:180.,0));
        else Mesh->SetRelativeLocationAndRotation(FVector(35000+(I==8?-1700:1700),24000+Sign*4010.,-324),FRotator(0,90,0));
    }
}

void ATidePawn::DriverEye(FVector& At,FRotator& Angle,float& Fov) const
{
    const bool Boat=Sailing();
    const FVector Dir=View.Vector();
    const float Factor=FMath::Abs(DriveSpeed)*.001f;
    const FVector Q=Position-HarbourDrive::Origin;
    const double X=FMath::Abs(Q.X),Y=FMath::Abs(Q.Y);
    const double Cross=FMath::Min(FMath::Min(X,FMath::Abs(X-3400.)),FMath::Abs(X-5170.));
    const bool Under=Boat && ((Y<1180. && Cross<1200.) || FMath::Abs(Y-2600.)<1110.);
    if(bBonnet || Under)
    {
        // A low bow camera clears the underside of every canal bridge.
        At=Position+Dir*(Boat?161.:111.)+FVector(0,0,Boat?211.+3*FMath::Sin(1.44*Clock):181.);
        Angle=FRotator(Boat?-9.:-8.,View.Yaw+SteerLook,0);
    }
    else
    {
        const FRotator Behind(0,View.Yaw+SteerLook,0);
        const double Reach=Boat?740.:504.;
        double Boom=Reach;
        if(!Boat)for(double Dist=85;Dist<Reach;Dist+=20)
        {
            const auto Spot=Q-Behind.Vector()*Dist;
            if(!HarbourDrive::Navigable(Spot.X,Spot.Y,12,false)){Boom=FMath::Max(127.,Dist-35.);break;}
        }
        At=Position-Behind.Vector()*Boom+FVector(0,0,Boat?454.:377.);
        Angle=(Position+Dir*(Boat?169.:93.)+FVector(0,0,Boat?102.:94.)-At).Rotation();
    }
    Fov=82+FMath::Min(Factor*6,7.f);
}

