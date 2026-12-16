#include "Tide.h"

// A six-minute harbour shift. Bell times are shared; a late visit to one
// address can't throw the next meeting out of step. Local metres run east,
// north from the island arch. Positive headings turn east from north.
namespace HarbourWatch
{
    constexpr double Period=360.;
    struct FVisit
    {
        int Who,At,Island;
        double East,North,Yaw;
        int Companion;
        const TCHAR* Task;
        FVector Centre() const {return ATidePawn::Pier(Island);}
        FVector Here() const {return Centre()+FVector(North*100.,East*100.,0.);}
        FVector Aisle() const
        {
            return FMath::Abs(East)>1.6 && FMath::Abs(North)>1.6?
                Centre()+FVector(FMath::Sign(North)*124.,East*100.,0.):Here();
        }
    };
    const FVisit Watch[] =
    {
        {0,0,0,5,1.1,0,-1,TEXT("Clearing the derrick pulley")},
        {0,36,0,14,-1.3,180,-1,TEXT("Counting crates bound for market")},
        {0,86,1,-10.6,-1.5,90,1,TEXT("Sharing coffee with Dita")},
        {0,153,0,4,-1.35,90,20,TEXT("Paying Rusk in fish")},
        {0,191,0,-7.2,4.1,0,-1,TEXT("Trying his luck at auction")},
        {0,227,0,6.6,3.3,90,4,TEXT("Singing an old boat song with Rue")},
        {0,266,0,-10.88,-3.7,180,-1,TEXT("Sorting the float line")},
        {0,299,0,1.34,13,0,-1,TEXT("Watching the returning boats")},
        {0,330,0,11,3.1,0,-1,TEXT("Recording the evening catch")},

        {1,0,1,6,-1.1,180,-1,TEXT("Unpacking cuttings")},
        {1,34,1,9,2.9,90,17,TEXT("Saving two pears for Pavi")},
        {1,85,1,-9.1,-1.5,-90,0,TEXT("Sharing coffee with Iven")},
        {1,114,1,-5.5,3.7,0,-1,TEXT("Stacking pears in straw")},
        {1,185,3,-9.12,-2.55,-90,3,TEXT("Remembering the old dormitory with Sol")},
        {1,246,1,-15,-1.3,180,-1,TEXT("Haggling for a cup of tea")},
        {1,295,1,7.1,2.75,0,-1,TEXT("Serving the late dumpling queue")},
        {1,330,1,11,-3.75,180,-1,TEXT("Covering the plants for the night")},

        {2,0,2,8,1,0,-1,TEXT("Collecting the council minutes")},
        {2,31,2,12.6,-1.2,180,-1,TEXT("Studying the memorial")},
        {2,80,2,-11.5,-1.35,90,4,TEXT("Checking the secret payroll with Rue")},
        {2,102,2,-15.6,4.1,90,13,TEXT("Taking the sealed mail from Leni")},
        {2,157,2,9.1,1.43,90,5,TEXT("Checking the night shift with Brack")},
        {2,203,2,5.4,4.3,0,-1,TEXT("Sorting the appeals")},
        {2,255,2,-8.2,-1.5,180,-1,TEXT("Counting the signatures")},
        {2,305,2,-4,1.45,0,-1,TEXT("Stamping furlough slips")},
        {2,340,2,15.2,3.95,0,-1,TEXT("Closing the council register")},

        {3,0,3,10.5,1,0,-1,TEXT("Setting the tide clock")},
        {3,38,3,5.5,4.55,0,-1,TEXT("Listening to the induction coils")},
        {3,72,3,-9.12,6.9,-90,9,TEXT("Comparing lenses with Yan")},
        {3,122,3,6,-2.25,180,-1,TEXT("Checking the telescope bearings")},
        {3,184,3,-11,-2.55,90,1,TEXT("Remembering the old dormitory with Dita")},
        {3,217,3,-5,-2.6,180,-1,TEXT("Feeding the silverbacks")},
        {3,278,5,9.12,4.85,90,5,TEXT("Testing a power relay with Brack")},
        {3,332,3,1.35,-10,0,-1,TEXT("Checking the south feeder")},

        {4,0,4,8,-1,180,-1,TEXT("Checking the cabaret list")},
        {4,80,2,-9.9,-1.35,-90,2,TEXT("Hiding the payroll with Vale")},
        {4,118,2,1.3,9,0,-1,TEXT("Waiting for the last court singer")},
        {4,165,0,-6,-3.7,180,-1,TEXT("Booking the auction caller")},
        {4,228,0,8.15,3.3,-90,0,TEXT("Singing an old boat song with Iven")},
        {4,285,2,-6.2,-1.4,180,-1,TEXT("Collecting the stage licence")},
        {4,337,4,-4.1,1.25,0,-1,TEXT("Checking the late door")},

        {5,0,5,4,-1.1,180,-1,TEXT("Checking the night crew")},
        {5,44,5,-10.88,6.7,90,18,TEXT("Matching motor harmonics with Corin")},
        {5,157,2,10.7,1.43,-90,2,TEXT("Disputing the shift list with Vale")},
        {5,276,5,10.88,4.85,-90,3,TEXT("Testing a power relay with Sol")},
        {5,317,5,-9.12,-5.6,180,-1,TEXT("Oiling the service winch")},
        {5,347,5,10.1,1.35,0,-1,TEXT("Making out the last call sheet")},

        {6,0,5,10.88,4.85,0,-1,TEXT("Copying the Gilt Crows manifest")},
        {6,36,5,-5,7.7,0,-1,TEXT("Weighing cargo at Quay Twelve")},
        {6,77,5,10,0.85,180,7,TEXT("Trading berth numbers with Viri")},
        {6,160,4,-10.88,-3.6,180,-1,TEXT("Checking tickets at the Black Iris")},
        {6,209,4,10.88,4.5,90,12,TEXT("Carrying a lamp for Aren")},
        {6,291,5,12.3,1.12,0,-1,TEXT("Checking the Crows gate")},
        {6,321,5,-11.7,7,0,-1,TEXT("Sending the last launch out")},

        {7,0,5,10.88,-4.85,180,-1,TEXT("Dyeing the Tide Hounds pennant")},
        {7,35,5,-7,-5.7,180,-1,TEXT("Sorting patches at Dry Dock")},
        {7,77,5,10,-0.85,0,6,TEXT("Trading berth numbers with Ludo")},
        {7,151,3,-9.12,-2.62,180,-1,TEXT("Testing dye against the silverbacks")},
        {7,221,1,-8.1,3.9,90,19,TEXT("Choosing a print colour with Elva")},
        {7,311,5,-7.8,-5.9,180,-1,TEXT("Matching the new crane flags")},
        {7,340,5,12.5,-1.2,180,-1,TEXT("Signing out the late crew")},

        {8,7,4,-8.6,3.9,0,-1,TEXT("Sewing the ruby backdrop")},
        {8,52,4,-6,-1.3,-90,14,TEXT("Fitting Marit's cuffs")},
        {8,95,4,14.7,-4.38,180,-1,TEXT("Collecting thread at the jazz bar")},
        {8,162,2,-6.8,-5.44,180,-1,TEXT("Collecting a widow's ribbon")},
        {8,230,0,-10.88,-6.88,180,-1,TEXT("Checking the knots in a net")},
        {8,303,2,-7.9,-1.23,180,-1,TEXT("Leaving the pennant cord")},

        {9,13,3,9.1,-2.3,180,-1,TEXT("Cleaning the instrument lens")},
        {9,72,3,-10.88,6.9,90,3,TEXT("Comparing lenses with Sol")},
        {9,113,3,-6.5,-2.51,180,-1,TEXT("Watching the fish in a lens")},
        {9,199,1,12,2.3,0,-1,TEXT("Collecting salt for polishing")},
        {9,278,3,-7.4,6.8,0,-1,TEXT("Aligning the gallery mirrors")},
        {9,323,3,14.5,-1.47,180,-1,TEXT("Looking through the scope")},

        {10,16,2,-6.9,-5.6,180,-1,TEXT("Laying out stretcher space")},
        {10,83,0,-5.8,4.2,0,-1,TEXT("Inspecting the fish auction floor")},
        {10,172,2,5.35,-1.6,90,11,TEXT("Planning a nursery round with Tess")},
        {10,237,4,-9.12,5.18,0,-1,TEXT("Testing the aisle with a stretcher")},
        {10,284,4,1.38,-11.3,180,-1,TEXT("Resting at the quay rail")},
        {10,330,2,-1.33,-10.8,0,-1,TEXT("Timing the walk to City Hall")},

        {11,16,1,10.88,-3.82,180,-1,TEXT("Picking mint for the mothers")},
        {11,114,2,6.05,4.45,0,-1,TEXT("Copying the birth returns")},
        {11,172,2,6.9,-1.6,-90,10,TEXT("Planning a nursery round with Rem")},
        {11,211,2,-12.9,-1.3,180,-1,TEXT("Filing six names with the clerk")},
        {11,270,0,-1.33,-8.6,0,-1,TEXT("Sending for a pilot")},
        {11,304,0,13.58,7.5,90,-1,TEXT("Meeting the midwife's boat")},

        {12,22,3,1.35,7.43,0,-1,TEXT("Adjusting the tide clock lamp")},
        {12,61,3,-13.2,6.86,0,-1,TEXT("Replacing a cracked globe")},
        {12,129,5,1.37,9.4,180,-1,TEXT("Checking the north gantry light")},
        {12,207,4,12.48,4.5,-90,6,TEXT("Trimming the wick for Ludo")},
        {12,247,4,-9.12,-3.5,180,-1,TEXT("Inspecting the projector lamp")},
        {12,326,5,1.3,9.61,0,-1,TEXT("Lighting the southern bridge")},

        {13,11,0,13.3,-2.43,180,-1,TEXT("Signing for the launch post")},
        {13,45,0,-4.7,3.7,0,-1,TEXT("Reading the crew list")},
        {13,102,2,-14,4.1,-90,2,TEXT("Delivering sealed papers to Vale")},
        {13,169,4,-10.88,-3.46,180,-1,TEXT("Leaving a letter at the cinema")},
        {13,212,4,13.74,-4.4,180,-1,TEXT("Collecting the club receipts")},
        {13,241,4,1.28,8.8,0,-1,TEXT("Waiting for a return fare")},
        {13,317,0,-11.63,4.26,0,-1,TEXT("Delivering the midnight bulletin")},

        {14,5,4,8.6,-4.55,180,-1,TEXT("Taking a sleeve measure")},
        {14,52,4,-7.64,-1.3,90,8,TEXT("Showing Bessa the new cuffs")},
        {14,128,5,-9.12,-5.35,180,-1,TEXT("Measuring a stoker's gloves")},
        {14,180,5,9.12,-4.9,180,-1,TEXT("Issuing the Hounds' winter coats")},
        {14,265,4,1.26,-10.8,0,-1,TEXT("Waiting for a late fitting")},
        {14,300,4,-9.12,5.29,0,-1,TEXT("Repairing a bodice")},
        {14,340,4,13.9,4.3,0,-1,TEXT("Collecting a costume deposit")},

        {15,33,2,-6.28,4.06,0,-1,TEXT("Looking for a missing receipt")},
        {15,147,3,1.31,7.64,180,-1,TEXT("Checking the tide clock against a stub")},
        {15,207,1,-6.2,-3.41,180,-1,TEXT("Following the tea delivery")},
        {15,294,0,7.8,-2.76,180,-1,TEXT("Taking a statement from the crew")},

        {16,12,2,9.1,-1.45,180,-1,TEXT("Reading the names on the bronze")},
        {16,100,3,-15,-2.65,180,-1,TEXT("Drawing water from the fish tanks")},
        {16,182,1,14.5,-3.95,-90,17,TEXT("Asking Pavi about orchard bark")},
        {16,222,1,7.6,3.04,0,-1,TEXT("Steeping mint for the late shift")},
        {16,336,2,-7.55,-1.33,180,-1,TEXT("Leaving a tonic with the registrar")},

        {17,8,1,-8.05,4.02,0,-1,TEXT("Checking the morning pears")},
        {17,34,1,10.88,2.9,-90,1,TEXT("Saving the seed pears with Dita")},
        {17,104,3,-1.3,7.9,0,-1,TEXT("Taking a barometer reading")},
        {17,182,1,12.96,-3.95,90,16,TEXT("Choosing orchard bark with Nessa")},
        {17,238,0,11.3,-2.72,180,-1,TEXT("Checking a consignment of grafts")},
        {17,301,1,-12.8,4.03,0,-1,TEXT("Dividing fruit among the porters")},
        {17,338,1,-7.2,-3.7,180,-1,TEXT("Taking tea by the glass arcade")},

        {18,16,5,-9.12,-5.32,180,-1,TEXT("Listening for a slipped belt")},
        {18,44,5,-9.12,6.7,-90,5,TEXT("Matching motor harmonics with Brack")},
        {18,109,3,6.8,4.55,0,-1,TEXT("Testing a pair of induction coils")},
        {18,159,3,-6.9,6.82,0,-1,TEXT("Timing the great whale chime")},
        {18,209,3,-1.32,7.6,0,-1,TEXT("Finding the tide clock's note")},
        {18,278,5,10.88,-4.97,180,-1,TEXT("Tuning the Crows' signal bell")},
        {18,321,5,-4.9,5.1,0,-1,TEXT("Listening at the gantry")},

        {19,19,1,-14.42,-1.28,180,-1,TEXT("Marking the tea wrappers")},
        {19,84,0,6.25,-2.85,180,-1,TEXT("Printing the lot tickets")},
        {19,141,0,-7.41,4,0,-1,TEXT("Reading the price board")},
        {19,221,1,-6.54,3.9,-90,7,TEXT("Choosing a print colour with Viri")},
        {19,283,1,12.91,-3.46,180,-1,TEXT("Pressing leaf impressions")},
        {19,321,1,7.37,3.2,0,-1,TEXT("Wrapping dumplings in clean sheets")},

        {20,18,0,-12.4,-6.79,180,-1,TEXT("Splicing the boat net")},
        {20,56,0,6.2,6.3,90,-1,TEXT("Checking the hoist rope")},
        {20,94,0,1.35,11.3,0,-1,TEXT("Checking a reed float against the tide")},
        {20,153,0,5.6,-1.35,-90,0,TEXT("Trading knots for Iven's fish")},
        {20,221,2,-7.7,-1.54,180,-1,TEXT("Registering a boat repair")},
        {20,272,2,1.42,10.4,0,-1,TEXT("Sharing a quay bench")},
        {20,322,0,-10.88,-3.24,180,-1,TEXT("Cutting the spare cord")},

        {21,23,2,15,4.13,0,-1,TEXT("Taking the salt tariff to council")},
        {21,86,0,1.3,-10.32,0,-1,TEXT("Inspecting the incoming salt")},
        {21,125,0,-13.12,4,0,-1,TEXT("Weighing salt for the fish sheds")},
        {21,219,1,10.88,2.87,0,-1,TEXT("Sampling the dumpling salt")},
        {21,302,3,-7.75,-2.62,180,-1,TEXT("Checking the salt in the nursery tank")},
    };

    // The six case verdicts reroute the people directly affected. The two
    // ferrymen also learn the same piece of music from opposite sides.
    const FVisit Day[] =
    {
        {0,36,0,-6.6,4,0,-1,TEXT("Selling the Crows their winter catch")},

        {1,295,1,-13.5,4,0,-1,TEXT("Rigging canvas above the fruit stalls")},

        {2,255,2,-11.4,1.58,0,-1,TEXT("Filing the musicians' claims")},

        {3,122,3,3.75,1.36,0,-1,TEXT("Sending power to the ice sheds")},

        {4,165,0,-11.69,4,0,-1,TEXT("Selling Sunday matinee tickets")},

        {5,317,5,-10.88,5.6,0,-1,TEXT("Hoisting the tram axle")},

        {6,36,5,-7.64,7.4,-90,-1,TEXT("Taking the Gilt Crows shift list")},

        {7,35,5,-10.88,-4.1,180,-1,TEXT("Dyeing pennants for the lifeboat")},
    };
    const FVisit Night[] =
    {
        {0,36,0,1.31,11.8,0,-1,TEXT("Preparing the night boat")},

        {1,295,1,1.22,-10.8,180,-1,TEXT("Hanging hammocks by the canal")},

        {2,255,2,-14.19,-5.45,180,-1,TEXT("Paying the players in cash")},

        {3,122,3,1.34,-10.4,180,-1,TEXT("Sending heat to the Hounds' shelter")},

        {4,165,0,6.23,5.72,90,-1,TEXT("Rehearsing for the dawn ferry")},

        {5,317,5,-1.41,-9.7,180,-1,TEXT("Loading the lifeboat sling")},

        {6,36,5,8.18,-0.68,90,7,TEXT("Rehearsing the ribbon tune with Viri")},

        {7,35,5,9.78,-0.68,-90,6,TEXT("Teaching Ludo to read the ribbon")},
    };

    FJobLeg Leg(const FVisit& A,const FVisit& B,double Speed,int Start)
    {
        FJobLeg L;
        L.Start=A.At-Start;
        L.Work=A.Task;
        L.Address=A.Island;
        L.Partner=A.Companion;
        L.Facing=A.Yaw;
        auto Add=[&](FVector Q)
        {
            const double Hop=L.Points.IsEmpty()?0.:(Q-L.Points.Last()).Size2D();
            if(!L.Points.IsEmpty() && Hop<=.1)return;
            L.Distances.Add((L.Distances.IsEmpty()?0.:L.Distances.Last())+Hop);
            L.Points.Add(Q);
        };
        auto Street=[&](FVector End)
        {
            const FVector First=L.Points.Last();
            const FVector Delta=End-First;
            if(Delta.Size2D()>800.)
            {
                const int K=FMath::Abs(Delta.X)>FMath::Abs(Delta.Y)?0:1;
                const double Dir=FMath::Sign(Delta[K]);
                FVector Point=First;
                Point[K]+=Dir*200.;
                Point[1-K]=A.Centre()[1-K]+Dir*(K==0?105.:-105.);
                Add(Point);
                Point[K]=End[K]-Dir*200.;
                Add(Point);
            }
            Add(End);
        };
        Add(A.Here());
        if(A.Island!=B.Island)
        {
            Add(A.Aisle());
            if(A.Island%2!=B.Island%2 && A.Island/2!=B.Island/2)
            {
                Add(A.Centre());
                Street(FVector(B.Centre().X,A.Centre().Y,0.));
                Add(B.Centre());
            }
            else
            {
                const int Cross=A.Island%2==B.Island%2?1:0;
                if(FMath::Abs(A.Aisle()[Cross]-A.Centre()[Cross])>160.)Add(A.Centre());
                Street(FMath::Abs(B.Aisle()[Cross]-B.Centre()[Cross])<=160.?B.Aisle():B.Centre());
            }
            Add(B.Aisle());
        }
        else if(FMath::Max(FMath::Abs(A.North),FMath::Abs(B.North))>1.6 &&
                FMath::Max(FMath::Abs(A.East),FMath::Abs(B.East))>1.6 && FMath::Abs(A.East-B.East)>.05)
        {
            Add(A.Aisle());
            if(FMath::Abs(A.East)<=1.6 || FMath::Abs(B.East)<=1.6)Add(A.Centre());
            Add(B.Aisle());
        }
        Add(B.Here());
        L.Ease=FMath::Min(.78,.4*L.Distances.Last()/Speed);
        L.Run=L.Distances.Last()/Speed+L.Ease;
        L.Hold=(B.At>A.At?B.At-A.At:Period+B.At-A.At)-L.Run;
        return L;
    }

    uint8 Order(const ATidePawn& Player,int I)
    {
        if(I>=6)return Player.Has(TEXT("duetdone"))?2:Player.Has(TEXT("settled5"))?1:0;
        if(Player.Has(FString::Printf(TEXT("crow%d"),I)))return 1;
        if(Player.Has(FString::Printf(TEXT("hound%d"),I)))return 2;
        return 0;
    }
}

void ATidePawn::BuildHarbourRounds()
{
    using namespace HarbourWatch;
    IslandRounds.Reset();CrowRounds.Reset();HoundRounds.Reset();CrewOrders.Init(0,VeyResidents);
    int Stops=0,Links=0;
    for(int I=0;I<VeyResidents;++I)
    {
        TArray<FVisit> Plan;
        for(auto& Visit:Watch)if(Visit.Who==I)Plan.Add(Visit);
        auto Compile=[&](const FVisit* Change)
        {
            FResidentRound Route;
            Route.Name=Rounds[I].Name;
            if(I<6)
            {
                const TCHAR* Owners[]={TEXT("Iven"),TEXT("Dita"),TEXT("Vale"),TEXT("Sol"),TEXT("Rue"),TEXT("Brack")};
                Route.Name=Owners[I];
            }
            Route.Speed=Rounds[I].Speed;
            Route.Scale=Rounds[I].Scale;
            Route.Lead=Period-Plan[0].At;
            Route.Duration=Period;
            if(Change)for(auto& Stop:Plan)if(Stop.At==Change->At)Stop=*Change;
            for(int K=0;K<Plan.Num();++K)
            {
                auto L=Leg(Plan[K],Plan[(K+1)%Plan.Num()],Route.Speed,Plan[0].At);
                if(bTest)
                {
                    bool Safe=L.Hold>3. && L.Points.Num()>1;
                    for(int N=1;N<L.Points.Num() && Safe;++N)
                    {
                        const FVector2D From(L.Points[N-1]),To(L.Points[N]);
                        const int Steps=FMath::CeilToInt((To-From).Size()/12.);
                        for(int S=0;S<=Steps && Safe;++S)
                        {
                            const auto At=FMath::Lerp(From,To,double(S)/Steps);
                            for(const auto& Wall:Uppers[FloorIndex].Walls)
                                if(Wall.ExpandBy(12.).IsInside(At)){Safe=false;break;}
                        }
                    }
                    if(!Safe)UE_LOG(LogTemp,Error,TEXT("TORRID HARBOUR FAIL route %d stop %d"),I,K);
                }
                Route.Legs.Add(MoveTemp(L));
            }
            return Route;
        };
        IslandRounds.Add(Compile(nullptr));
        Stops+=Plan.Num();
        for(auto& Item:Plan)if(Item.Companion>=0)++Links;
        if(I<8)
        {
            CrowRounds.Add(Compile(&Day[I]));
            HoundRounds.Add(Compile(&Night[I]));
            CrewOrders[I]=Order(*this,I);
            if(CrewOrders[I])IslandRounds[I]=CrewOrders[I]==1?CrowRounds[I]:HoundRounds[I];
        }
    }
    UE_LOG(LogTemp,Display,TEXT("TORRID HARBOUR %d circuits %d stops %d meetings"),IslandRounds.Num(),Stops,Links/2);
}

void ATidePawn::IslandPeople(float Dt)
{
    using namespace HarbourWatch;
    if(IslandRounds.Num()!=VeyResidents)BuildHarbourRounds();
    if(State==EPage::Walk)HarbourClock=FMath::Fmod(HarbourClock+Dt,float(Period));
    // Change the next job only on a shared leg. A ruling taken in the
    // middle of a shift never teleports its worker to the other pier.
    for(int I=0;I<8;++I)
    {
        const uint8 Wanted=Order(*this,I);
        if(!Wanted || CrewOrders[I]==Wanted)continue;
        auto& Active=IslandRounds[I];
        const auto& Next=Wanted==1?CrowRounds[I]:HoundRounds[I];
        const double T=FMath::Fmod(HarbourClock+Active.Lead,Period);
        int K=Active.Legs.Num()-1;
        while(K>0 && T<Active.Legs[K].Start)--K;
        const auto& A=Active.Legs[K];
        const auto& B=Next.Legs[K];
        if(T-A.Start>.65 && A.Points[0].Equals(B.Points[0]) && A.Points.Last().Equals(B.Points.Last()))
        {
            Active=Next;CrewOrders[I]=Wanted;
        }
    }
    AdvanceRounds(Dt);
    for(int I=0;I<VeyResidents;++I)
    {
        auto& Pose=CurrentRounds[I];
        if(!Pose.Stationary)continue;
        const auto& Stop=IslandRounds[I].Legs[Pose.Stop];
        const int Mate=Stop.Partner;
        if(Mate<0)continue;
        const auto& Other=CurrentRounds[Mate];
        const auto& OtherStop=IslandRounds[Mate].Legs[Other.Stop];
        if(!Other.Stationary || OtherStop.Partner!=I || (Pose.Base-Other.Base).Size2D()>238.)
        {
            Occupations[I]=TEXT("Waiting for ")+IslandRounds[Mate].Name;
            continue;
        }
        const double Opening=FMath::Min(Pose.Seconds,Other.Seconds);
        const double Closing=FMath::Min(Stop.Hold-Pose.Seconds,OtherStop.Hold-Other.Seconds);
        Pose.Chat=FMath::SmoothStep(.15,.94,FMath::Min(Opening,Closing))*(1.-CitizenPause[I]);
        Pose.Work*=1.-.91*Pose.Chat;
        if(Mate==TalkingCitizen)Pose.Chat=0.;
    }
}

int32 ATidePawn::HarbourDistrict(int32 I) const
{
    if(!Islands() || !StreetFeet.IsValidIndex(I) || StreetFeet[I].Y<18000.)return I<6 && I>=0?I:5;
    const auto& Feet=StreetFeet[I];
    return (Feet.Y>24000?1:0)+(Feet.X>36700?0:Feet.X>33300?2:4);
}

FString ATidePawn::HarbourActivity(int32 I) const
{
    if(!IslandRounds.IsValidIndex(I) || !CurrentRounds.IsValidIndex(I))return {};
    const auto& P=CurrentRounds[I];
    const auto& R=IslandRounds[I];
    if(P.Stationary)return Occupations[I];
    const auto& There=R.Legs[(P.Stop+1)%R.Legs.Num()];
    if(There.Partner>=0)return TEXT("Going to meet ")+IslandRounds[There.Partner].Name;
    return TEXT("Walking to ")+IslandName(There.Address);
}

FString ATidePawn::HarbourBond(int32 I) const
{
    const TCHAR* Bonds[]={
        TEXT("Dita kept a key to his boat."),TEXT("Grew up with Sol in the dormitories."),
        TEXT("Keeps the pit payroll with Rue."),TEXT("Apprenticed beside Brack."),
        TEXT("Sang for herrings with Iven."),TEXT("Disputes the night shift with Vale."),
        TEXT("Gilt Crows. Viri marked his boat."),TEXT("Tide Hounds. Her brother rows for the Crows."),
        TEXT("Binds the seams on Marit's coats."),TEXT("Grinds the lenses for Sol."),
        TEXT("Keeps a cot for Tess's patients."),TEXT("Shares a nursery round with Rem."),
        TEXT("Lights Ludo's last crossing."),TEXT("Carries Vale's sealed letters."),
        TEXT("Orders red thread from Bessa."),TEXT("Owes Leni a missing receipt."),
        TEXT("Buys orchard bark from Pavi."),TEXT("Keeps the clean bark for Nessa."),
        TEXT("Tunes the drives for Brack."),TEXT("Prints the patterns Viri dyes."),
        TEXT("Takes fish from Iven for repairs."),TEXT("Weighs Iven's salt by hand.")};
    const TCHAR* Crows[]={TEXT("Dita has her money back."),TEXT("The Crows rigged her canopy."),
        TEXT("Rue's players claim their arrears."),TEXT("Brack linked the ice sheds."),
        TEXT("Iven sings the Sunday matinee."),TEXT("Vale cleared the tram axle.")};
    const TCHAR* Hounds[]={TEXT("Dita has a berth on his boat."),TEXT("Twelve porters sleep in slings."),
        TEXT("Rue's musicians kept their aliases."),TEXT("Brack connected the shelter heat."),
        TEXT("Iven sings on the dawn crossing."),TEXT("Vale cleared the lifeboat.")};
    if(I<0 || I>=VeyResidents)return {};
    if(I<6)
    {
        const uint8 Result=HarbourWatch::Order(*this,I);
        if(Result)return Result==1?Crows[I]:Hounds[I];
    }
    if((I==6 || I==7) && Has(TEXT("duetdone")))return TEXT("Two crews share the front seats.");
    if((I==6 || I==7) && Has(TEXT("duetreply")))return TEXT("Viri has dyed the ribbon score.");
    return Bonds[I];
}
