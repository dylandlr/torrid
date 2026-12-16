#include "Tide.h"

// Unreal X runs north and Y runs east. Build a reverse flood once per selected
// address so moving around a bench only needs a new trace, not another search.
namespace WardWalk
{
    constexpr int NX=389, NY=309, N=NX*NY;
    constexpr double West=-3850, South=30150, Step=25;
    constexpr int Wall=-2, Open=-1;
    FVector2D Point(int Cell){return {South+Step*(Cell%NX),West+Step*(Cell/NX)};}
    int X(double A){return FMath::Clamp(FMath::RoundToInt((A-South)/Step),0,NX-1);}
    int Y(double A){return FMath::Clamp(FMath::RoundToInt((A-West)/Step),0,NY-1);}

    // Exact segment test against the same padded volumes used by StreetMove.
    bool Clear(const TArray<FBox2D>& Blocks,FVector2D A,FVector2D B)
    {
        const auto V=B-A;
        for(const FBox2D& Box:Blocks)
        {
            if((A.X<=Box.Min.X && B.X<=Box.Min.X)||(A.Y<=Box.Min.Y && B.Y<=Box.Min.Y)||
               (A.X>=Box.Max.X && B.X>=Box.Max.X)||(A.Y>=Box.Max.Y && B.Y>=Box.Max.Y))continue;
            double Lo=0,Hi=1;
            auto Clip=[&](double Start,double Delta,double Low,double High)
            {
                if(FMath::Abs(Delta)<1.e-7)return;
                double U=(Low-Start)/Delta,R=(High-Start)/Delta;
                Lo=FMath::Max(Lo,FMath::Min(U,R)); Hi=FMath::Min(Hi,FMath::Max(U,R));
            };
            Clip(A.X,V.X,Box.Min.X,Box.Max.X); Clip(A.Y,V.Y,Box.Min.Y,Box.Max.Y);
            if(Lo<Hi)return false;
        }
        return true;
    }
    int Join(const TArray<FBox2D>& Blocks,const TArray<int32>& Field,FVector2D At,bool Goal)
    {
        int CentreX=X(At.X),CentreY=Y(At.Y),Best=INDEX_NONE;
        double Limit=1.e9;
        for(int j=FMath::Max(0,CentreY-4);j<=FMath::Min(NY-1,CentreY+4);++j)
        for(int i=FMath::Max(0,CentreX-4);i<=FMath::Min(NX-1,CentreX+4);++i)
        {
            int Index=i+j*NX;
            if(Goal?Field[Index]==Wall:Field[Index]<0)continue;
            double D=(Point(Index)-At).SizeSquared();
            if(D<Limit && Clear(Blocks,At,Point(Index))){Best=Index;Limit=D;}
        }
        return Best;
    }
}
void ATidePawn::PlanStreet(FVector From,int Address)
{
    using namespace WardWalk;
    WalkLine.Reset();
    if(Homes.Num()!=18 || Doorways.Num()!=18)return;
    FVector2D Origin(From),Target(30300,0);
    if(Homes.IsValidIndex(Address))
    {
        Target=FVector2D(Homes[Address].At);
        Target.X+=Doorways[Address].X>Target.X?113.:-113.;
        if(Errand>=0)for(const auto& Landing:Landings)
            if(Landing.Home==Address && Landing.Panel()==Aim)Target=FVector2D(Landing.Spawn);
    }
    if(Address>=18 && StreetFeet.IsValidIndex(Address-18))
    {
        Target=FVector2D(StreetFeet[Address-18]);
        if(Clear(Walls,Origin,Target))
        {
            WalkLine.Add(From);
            WalkLine.Add(FVector(Target,167));
            return;
        }
    }
    if(FieldAddress!=Address || StreetField.Num()!=N)
    {
        FieldAddress=Address;
        StreetField.Init(Open,N);
        // Leave enough room at corners for a player to turn. Even the
        // narrowest padded volume is wider than a four-way grid step.
        for(const auto& Block:Walls)
        {
            auto Box=Block.ExpandBy(12.);
            int L=X(Box.Min.X),R=X(Box.Max.X),B=Y(Box.Min.Y),T=Y(Box.Max.Y);
            for(int j=B;j<=T;++j)for(int i=L;i<=R;++i) StreetField[j*NX+i]=Wall;
        }
        const int Goal=Join(Walls,StreetField,Target,true);
        if(Goal<0)return;
        TArray<int32> Queue;
        Queue.Reserve(N);
        Queue.Add(Goal); StreetField[Goal]=Goal;
        for(int Cursor=0;Cursor<Queue.Num();++Cursor)
        {
            const int Here=Queue[Cursor];
            auto Add=[&](int To)
            {
                if(StreetField[To]==Open){StreetField[To]=Here;Queue.Add(To);}
            };
            if(Here>=NX)Add(Here-NX);
            if(Here<N-NX)Add(Here+NX);
            if(Here%NX)Add(Here-1);
            if(Here%NX<NX-1)Add(Here+1);
        }
    }
    auto Place=[&](FVector2D A){WalkLine.Add(FVector(A,167));};
    Place(Origin);
    if(Clear(Walls,Origin,Target)){Place(Target);return;}
    int Current=Join(Walls,StreetField,Origin,false);
    if(Current<0){WalkLine.Reset();return;}
    FVector2D Anchor=Origin;
    while(StreetField[Current]!=Current)
    {
        const int Next=StreetField[Current];
        if(!Clear(Walls,Anchor,Point(Next)))
        {
            Anchor=Point(Current);
            Place(Anchor);
        }
        Current=Next;
    }
    if(!Clear(Walls,Anchor,Target))Place(Point(Current));
    Place(Target);
}

bool ATidePawn::CheckStreetPlans()
{
    if(Homes.Num()!=18)return false;
    // The lift and every desk must reach one another in both directions.
    TArray<FVector> Starts;
    Starts.Add({30300,0,167});
    for(int i=0;i<Homes.Num();++i)
    {
        FVector Point=Homes[i].At;
        Point.X+=Doorways[i].X>Point.X?113.:-113.;
        Starts.Add(Point);
    }
    for(int i=-1;i<Homes.Num();++i)
    {
        for(const FVector& Start:Starts)
        {
            PlanStreet(Start,i);
            if(WalkLine.Num()<2 || (WalkLine.Last()-Starts[i+1]).Size2D()>.1)return false;
            for(int j=1;j<WalkLine.Num();++j)
                if(!WardWalk::Clear(Walls,FVector2D(WalkLine[j-1]),FVector2D(WalkLine[j])))return false;
        }
    }
    PlanStreet(Position,Record);
    return true;
}
