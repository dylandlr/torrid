// One permanent directory number per survey plot. Scramble the sequence with
// a coprime stride so adjacent tenancies do not share the same proprietor.
#include "Letterpress.inl"
static int TradeOf(const FLot& L)
{
    if(L.Arcade)return L.Arcade==1?6:9;
    int N=int((int64(L.Directory)*104729+59377)%(64*32*32*26*16));
    return (N%16+Key(N/16,17,333)%16)%16;
}
namespace RegisterNames
{
    static const TCHAR* Given[]={
        TEXT("Sam"),TEXT("Ivy"),TEXT("Lark"),TEXT("Oren"),TEXT("Nell"),TEXT("Tom"),TEXT("Ida"),TEXT("Emil"),
        TEXT("Anya"),TEXT("Ria"),TEXT("Otis"),TEXT("Ada"),TEXT("Kit"),TEXT("Leif"),TEXT("Jo"),TEXT("Eli"),
        TEXT("Ula"),TEXT("Mira"),TEXT("Hugo"),TEXT("Abe"),TEXT("Vera"),TEXT("Mina"),TEXT("Milo"),TEXT("Finn"),
        TEXT("Fay"),TEXT("Kian"),TEXT("Mai"),TEXT("Sia"),TEXT("Rey"),TEXT("Remy"),TEXT("Eda"),TEXT("Gil"),
        TEXT("Ari"),TEXT("Sol"),TEXT("Pia"),TEXT("Erin"),TEXT("Lise"),TEXT("Ben"),TEXT("Cleo"),TEXT("Joss"),
        TEXT("Pip"),TEXT("Tess"),TEXT("Ike"),TEXT("Ed"),TEXT("Asha"),TEXT("Luz"),TEXT("Ash"),TEXT("Ray"),
        TEXT("Rue"),TEXT("Wes"),TEXT("Yun"),TEXT("Ruth"),TEXT("Ilya"),TEXT("Jan"),TEXT("Uma"),TEXT("Kai"),
        TEXT("Dora"),TEXT("Ali"),TEXT("Gus"),TEXT("Ned"),TEXT("Ines"),TEXT("Aya"),TEXT("Jin"),TEXT("Cole")};
    static const TCHAR* Roots[]={TEXT("Black"),TEXT("Glen"),TEXT("Hart"),TEXT("Bran"),TEXT("Cor"),TEXT("Gil"),TEXT("Lock"),TEXT("Moor"),
        TEXT("Car"),TEXT("Wen"),TEXT("Ire"),TEXT("Ar"),TEXT("Fox"),TEXT("Bram"),TEXT("Kell"),TEXT("Hall"),
        TEXT("Har"),TEXT("Voss"),TEXT("Win"),TEXT("Far"),TEXT("Dun"),TEXT("Ed"),TEXT("Cal"),TEXT("Sil"),
        TEXT("Red"),TEXT("Whit"),TEXT("Bar"),TEXT("Fleet"),TEXT("Gale"),TEXT("Clay"),TEXT("Gold"),TEXT("Ash")};
    static const TCHAR* Ends[]={TEXT("wood"),TEXT("ley"),TEXT("ton"),TEXT("lin"),TEXT("man"),TEXT("ward"),TEXT("shaw"),TEXT("worth"),
        TEXT("field"),TEXT("ford"),TEXT("combe"),TEXT("lock"),TEXT("wick"),TEXT("land"),TEXT("hill"),TEXT("well"),
        TEXT("burn"),TEXT("mar"),TEXT("way"),TEXT("wyn"),TEXT("stone"),TEXT("dale"),TEXT("hurst"),TEXT("den"),
        TEXT("brook"),TEXT("borne"),TEXT("mere"),TEXT("wall"),TEXT("win"),TEXT("son"),TEXT("ham"),TEXT("by")};
    static const char* Trades[8][16]={
        {"Court","Houses","Gardens","Mansions","Lodgings","Terrace","Gate","Tenements","Heights","Mews","Cloisters","Arms","Chambers","Walk","Rookery","Cooperative"},
        {"General Store","Bookshop","Chandlery","Tea Rooms","Sundries","Dry Goods","Tide Almanacs","Paper & Ink","Reading Parlour","Emporium of Appliances","Atlas Room","Second Editions","Mercantile","Stationery","Night Library","Map House"},
        {"Boiler Works","Chain Works","Pump House","Brass Foundry","Dry Dock","Valve Works","Spindle Works","Pipe Mill","Guild Forge","Clock Works","Lift Works","Ironmongery","Bell Foundry","Copper Works","Machine Hall","Pressure Works"},
        {"Water Accounts","Court of Fares","Loss Registry","Weights & Measures","Pension Office","Storm Brokers","Ferry Trust","Notaries","Rain Exchange","Consulate","Salt Bank","Countersigners","Pilot Agency","Insurance","Clearing House","Meter Office"},
        {"Recovery Rooms","Apothecary","Clinic","Ward Hospital","Sanatorium","Physic House","Sleep Ward","Dispensary","Surgeons","Infirmary","Relief Rooms","Charity Ward","Water Cure","Medical College","Salt Baths","Nursing House"},
        {"Music Hall","Little Theatre","Grand Palace","Varieties","Playhouse","Lantern Shows","Assembly Rooms","Royal Opera","Puppet House","Winter Palace","Hippodrome","Concert Hall","Panorama","Electric Theatre","Orpheum","Velvet Stage"},
        {"Provisioners","Produce Market","Spice Hall","Fruit Arcade","Tinned Pears","Green Market","Salt Fish","Night Bazaar","Auction Hall","Market Stalls","Coffee & Tea","Ferry Stores","Tea Market","Merchants Hall","Pickle Market","Pastry Hall"},
        {"Hotel","Grand Hotel","Pilots Inn","Hostel","Boarding House","Rest House","Hostelry","Pension","Guest Rooms","Palace Hotel","Travellers Inn","Suites","House of Rest","Steam Rooms","Lodging House","Royal Hotel"}
    };
}
static FString TradingName(const FLot& L)
{
    if(L.Arcade==1)return TEXT("The Salt Hall");
    if(L.Arcade==2)return TEXT("Mira Lockley");
    if(L.Arcade==3)return TEXT("E. Linn & Sons");
    if(L.Arcade==4)return TEXT("Orr & Finch");
    if(L.Arcade==5)return TEXT("Nine Reeds");
    using namespace RegisterNames;
    constexpr int64 Names=64*32*32*26*16;
    int N=int((int64(L.Directory)*104729+59377)%Names);
    int Trade=TradeOf(L);N/=16;
    int G=N%64;N/=64;
    int Middle=N%26;N/=26;
    FString Family=FString(Roots[N%32])+Ends[N/32];
    FString Shop=ANSI_TO_TCHAR(Trades[L.Kind][Trade]);
    if(!N && !Middle)return FString::Printf(TEXT("%s's %s"),Given[G],*Shop);
    if(!Middle)return FString::Printf(TEXT("%s %s's %s"),Given[G],*Family,*Shop);
    FString Patron=(Middle<=8 || Middle>=21)?FString::Printf(TEXT("%s %c. %s"),Given[G],TCHAR('A'+Middle),*Family):
        FString::Printf(TEXT("%s %s"),Given[G],*Family);
    if(Middle>=9 && Middle<=20)
    {
        static const TCHAR* Places[]={TEXT("Bell"),TEXT("Salt"),TEXT("Crown"),TEXT("Pear"),TEXT("Oar"),TEXT("Copper"),TEXT("Anchor"),TEXT("Brass"),TEXT("Tide"),TEXT("West"),TEXT("Lime"),TEXT("Crane")};
        return FString::Printf(TEXT("%s's %s   /   %s %s"),Given[G],*Shop,Places[Middle-9],*Family);
    }
    if(L.Kind==0)return Patron+TEXT(" ")+Shop;
    if(Trade%4==1 || L.Kind==5)return FString::Printf(TEXT("The %s of %s"),*Shop,*Patron);
    if(Trade%4==3)return Patron+TEXT(" & Sons   /   ")+Shop;
    return Patron+TEXT("'s ")+Shop;
}
static void Type(FPen& P,FString Text,int Font,double X,double Y,double H,double Width,double Size,uint32 Hue,double Glow)
{
    if(Font==0 || Font==3)Text=Text.ToUpper();
    double Advance=0;
    auto Get=[Font](TCHAR C)->const FLetterCut& {return LetterIndex[Font*95+FMath::Clamp(int(C)-32,0,94)];};
    for(TCHAR C:Text)Advance+=Get(C).Advance+37;
    double Scale=FMath::Min(Size/1000.,Width/Advance);
    double U=X+Advance*Scale*.5;
    for(TCHAR C:Text)
    {
        auto& Cut=Get(C);
        auto At=[&](int I){return Z(U-Scale*BrassCuts[I],Y,H+Scale*(BrassCuts[I+1]-302));};
        for(int I=Cut.Offset;I<Cut.Offset+6*Cut.Count;I+=6)
            P.Quad(At(I),At(I+2),At(I+4),At(I+4),Hue,2,Glow);
        U-=(Cut.Advance+37)*Scale;
    }
}
static void ShopBoard(FPen& P,const FLot& L,uint32 Wall)
{
    double D=(L.Kind==5||L.Kind==7)?1.49:(L.Kind==1||L.Kind==6)?1.24:.74;
    double Y=-D-.146,H=3.208,W=FMath::Min(L.Width-2.2,9.2);
    uint32 Black[]={0x123641,0x481c27,0x1e4942,0x242535,0x3e2120,0x532a21,0x293729,0x1b344a};
    int Face=(L.Seed/17)%4,Variant=(L.Seed/5)%5;
    uint32 Metal=Variant==2?0xb47546:0xc59b56;
    P.Box(0,Y+.108,H,W,.216,.73,Black[L.Seed%8],Variant==3?4:2);
    for(int S:{-1,1})
    {
        P.Box(0,Y-.01,H+.339*S,W+.03,.044,.042,Metal,1);
        P.Box((W*.5-.11)*S,Y-.016,H,.051,.065,.713,Metal,1);
        if(Variant%2==0)P.Box(S*(W*.5-.27),Y-.019,H,.12,.04,.398,Wall,1,.28);
    }
    FString Name=TradingName(L);
    int Slash=Name.Find(TEXT("   /   "));
    if(Slash>=0 || (Name.Len()>25 && W<8))
    {
        int Split=Slash>=0?Slash:Name.Find(TEXT(" "),ESearchCase::CaseSensitive,ESearchDir::FromStart,Name.Len()/2-3);
        Type(P,Name.Left(Split),Face,0,Y-.03,H+.135,W-.72,.323,0xffebbe,.72);
        Type(P,Name.Mid(Split+(Slash>=0?7:1)),(Face+2)%4,0,Y-.03,H-.155,W-.72,.265,0xffcd7b,.75);
    }
    else Type(P,Name,Face,0,Y-.03,H,W-.79,.549,Variant==1?0x8fe6de:0xffebce,.73);
}
