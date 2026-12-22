#include "Advance.inl"
void ABellHUD::DrawHUD()
{
    Super::DrawHUD();
    auto* P=Cast<ABellPilot>(GetOwningPawn());
    if(!P || !Canvas)return;
    bool Starting=!P->Ready() && P->Shot.IsEmpty();
    if(!P->VisibleHud() && !Starting)return;
    if(!Letterpress)Letterpress=Yard::Asset<UTexture2D>(TEXT("T_Letterpress"));
    if(!Letterpress)return;
    const float W=Canvas->SizeX,H=Canvas->SizeY,F=FMath::Min(W/1920.f,H/1080.f);
    const float R=W/F,B=H/F;
    const FLinearColor Cream(1,.930f,.766f,.98f),Gold(1,.658f,.306f,.98f),Mint(.44f,1,.81f,.99f),
                       Ink(.006f,.014f,.016f,.78f),Pearl(.94f,.95f,.90f,.92f);
    auto Line=[&](float X,float Y,float U,float V,FLinearColor Col,float Weight=1.f)
    {
        DrawLine(X*F,Y*F,U*F,V*F,Col,Weight*F);
    };
    auto Type=[&](const FString& T,float X,float Y,float Size,FLinearColor Color,int Face=0,float Tracking=0.f,float Anchor=0.f)
    {
        const float S=Size/90.f;
        float Width=-Tracking;
        for (TCHAR C:T) Width+=S*Widths[Face][FMath::Clamp((int)C-32,0,95)]/16.f+Tracking;
        X-=Anchor*Width;
        for(TCHAR C:T)
        {
            int I=FMath::Clamp((int)C-32,0,95);
            if(I)
            {
                auto Print=[&](float Dy,FLinearColor Colorant){
                    DrawTexture(Letterpress,(X-12*S)*F,(Y-94*S+Dy)*F,128*S*F,128*S*F,(I%16)/16.f,(I/16+6*Face)/16.f,
                                .0625f,.0625f,Colorant,BLEND_Translucent);
                };
                Print(1.6f,Ink);
                Print(0,Color);
            }
            X+=S*Widths[Face][I]/16.f+Tracking;
        }
    };
    auto Vee=[&](float X,float Y,float D,FLinearColor C)
    {
        for(float Dir:{-1.f,1.f})
        {
            Line(X,Y,X+Dir*D,Y-.72f*D,Ink,5);
            Line(X,Y,X+Dir*D,Y-.72f*D,C,2.2f);
        }
    };
    if(Starting)
    {
        DrawRect(FLinearColor(.003f,.009f,.012f,1),0,0,W,H);
        Type(TEXT("OLD CHIMES     /     PRESSURE YARD"),R*.5,B*.476,19,Gold,0,3,.5);
        Type(TEXT("Warden 06"),R*.5,B*.54,50,Cream,1,0,.5);
        return;
    }
    if(!P->Ready())return;
    for(int I=0;I<56;I++)
    {
        float A=1-I/56.f;
        DrawRect(FLinearColor(.002f,.008f,.009f,.57f*A*A),0,I*5*F,W,5.05f*F);
        DrawRect(FLinearColor(.002f,.008f,.009f,.67f*A*A),0,H-(I+1)*4*F,W,4.02f*F);
    }
    float Foot=B-59;
    if(P->bInspect)
    {
        Type(TEXT("WARDEN    /    06"),56,64,19,Gold,0,3);
        const TCHAR* Titles[]={TEXT("Standby"),TEXT("Walk"),TEXT("Drive"),TEXT("Pressure release"),TEXT("Tram signal")};
        Type(Titles[P->Showcase],54,115,41,Cream,1);
        Type(P->bFreeze?TEXT("PAUSED"):P->bExpanded?TEXT("ASSEMBLIES"):TEXT("SERVICE VIEW"),R-55,64,18,Gold,0,2,1);
        Type(TEXT("W S   Height       A D   Orbit       Wheel   Zoom       Q   Motion       Space   Pause       E   Explode       Tab   Resume"),R/2,Foot,20,Cream,0,.42f,.5f);
        return;
    }
    if(P->bComplete)
    {
        Type(TEXT("OLD CHIMES    /    03  OF  03"),56,62,18,Mint,0,2.4f);
        Type(TEXT("Pressure restored"),54,114,43,Cream,1);
        Type(FString::Printf(TEXT("Line clear   /   %.1f s     Backspace   Restart"),P->FinishTime),56,152,21,Pearl,0,.6f);
    }
    else
    {
        Type(TEXT("OLD CHIMES     /     RELAY RUN"),56,61,17,Gold,0,2.35f);
        Type(FString::Printf(TEXT("Prime the %s relay"),Yard::Lines[P->ActivePads]),54,111,39,Cream,1);
        for(int I=0;I<3;++I)
        {
            const float A=57+I*43;
            Line(A,136,A+37,136,Ink,6);
            Line(A,135,A+37,135,I<P->ActivePads?Mint:I==P->ActivePads?Gold:FLinearColor(.57f,.56f,.52f,.72f),3);
        }
        Type(FString::Printf(TEXT("0%d   /   03"),P->ActivePads+1),211,141,18,Cream,0,.7f);
        FVector2D Pt;
        FVector Pos=P->Destination()+FVector(0,0,80);
        bool bAhead=GetOwningPlayerController()->ProjectWorldLocationToScreen(Pos,Pt,true);
        if(!bAhead)
        {
            FRotator Rot;FVector Eye; GetOwningPlayerController()->GetPlayerViewPoint(Eye,Rot);
            float Side=FVector::DotProduct(Pos-Eye,Rot.RotateVector(FVector::RightVector));
            Pt.X=(Side<0?0:W);Pt.Y=H*.48f;
        }
        float Px=FMath::Clamp((float)Pt.X/F,73.f,R-73),Py=FMath::Clamp((float)Pt.Y/F,169.f,B-218);
        if(P->InRange() || P->bPurging)
        {
            FString Prompt=P->bPurging?TEXT("VENTING"):TEXT("R    /    VENT PRESSURE");
            Type(Prompt,R*.5f,Foot-70,21,Cream,0,2.1f,.5f);
            if(P->bPurging)
            {
                Line(R*.5f-85,Foot-53,R*.5f+85,Foot-53,Ink,5);
                Line(R*.5f-85,Foot-53,R*.5f-85+170*P->Purge,Foot-53,Mint,3);
            }
        }
        else
        {
            if(Px>R*.19f && Px<R*.463f && Py>213.f) Px=R*.472f;
            Vee(Px,Py,11,Gold);
            Type(FString::Printf(TEXT("%.1f m"),P->TargetDistance*.01f),Px,Py-18,20,Cream,0,.24f,.5f);
        }
    }
    Type(TEXT("WARDEN     06"),55,Foot-54,17,Gold,0,2.1f);
    Type(FString::Printf(TEXT("%03d"),FMath::RoundToInt(P->Charge)),54,Foot-6,43,Cream,0,1);
    Type(P->bLatched?TEXT("LOW PRESSURE"):TEXT("PRESSURE"),153,Foot-20,16,Pearl,0,1.6f);
    for(int I=0;I<20;++I)
    {
        const float X=155+I*9;
        Line(X,Foot-10,X,Foot-2,Ink,7);
        if(I*5<P->Charge)Line(X,Foot-11,X,Foot-3,I<5?Gold:Pearl,5);
    }
    Type(TEXT("WASD   Move       Shift   Drive       R   Vent       F   Signal       Tab   Inspect       H   HUD"),R-57,Foot,21,Cream,0,.35f,1.f);
}
