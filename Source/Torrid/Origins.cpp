#include "Tide.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
namespace GuildInk
{
    const FLinearColor Paper(.97f,.84f,.65f);
    const FLinearColor Brass(.94f,.55f,.20f);
    const FLinearColor Teal(.27f,.89f,.83f);
    const FLinearColor Light(.93f,.90f,.80f);
    const FLinearColor Muted(.65f,.67f,.62f);
    const FLinearColor Dark(.0034f,.0043f,.0062f,.98f);
    const FLinearColor Stroke(.79f,.46f,.18f,.53f);
    const FLinearColor Shade(.001f,.004f,.006f,.58f);
    FLinearColor Alpha(FLinearColor C,float A){ C.A=A; return C; }
}



void ATideHUD::OriginCards()
{
    using namespace GuildInk;
    const float Y=H*.5f-355,L=W*.5f-62;
    Rect(0,0,W,H,Alpha(Dark,.78f));
    Wash(L-380,0,450,H,Dark,.22f,.98f);
    Rect(L+70,0,W-L-70,H,Dark);
    float MX=0,MY=0;
    bool Mouse=PlayerOwner->GetMousePosition(MX,MY)&&!P->bTest;
    FVector2D Pointer(MX/Unit,MY/Unit);
    bool Moved=(LastMouse-Pointer).SizeSquared()>1;
    LastMouse=Pointer;
    P->ChoiceBounds.Reset();
    P->Hover=INDEX_NONE;
    Text(TEXT("Vey, day of the sale"),L,Y,24,Brass,2);
    Text(TEXT("What is your trade?"),L,Y+39,54,Paper,2);
    Wrap(P->Body,L,Y+130,680,25,Light,2,1.16f);
    const TCHAR* Roles[]={TEXT("City clerk"),TEXT("Canal rigger"),TEXT("Ward medic")};
    for(int i=0;i<3;i++)
    {
        float T=Y+288+117*i;
        P->ChoiceBounds.Emplace(FVector2D(L*Unit,T*Unit),FVector2D((L+700)*Unit,(T+117)*Unit));
        if(Mouse && Pointer.X>=L && Pointer.X<L+700 && Pointer.Y>=T && Pointer.Y<T+117)
        {
            if(Moved) P->Select(i);
            P->Hover=i;
        }
        bool Hot=P->Selected==i;
        if(Hot)
        {
            Line(L-18,T+32,L+10,T+32,Brass,2);
        }
        Text(FString::FromInt(i+1),L+24,T+18,22,Hot?Brass:Muted,2);
        Text(Roles[i],L+63,T+8,34,Hot?Brass:Paper,2);
        Wrap(P->Options[i],L+64,T+56,610,21,Hot?Light:Muted,0,1.14f);
    }
    float Wide=FMath::Min(L-30,H*.79f);
    float X=L-30-Wide, Crop=.495f*H/Wide;
    DrawTexture(P->Origins,X*Unit,0,Wide*Unit,H*Unit,(P->Selected+.005f)/3,.43f-Crop*.5f,.99f/3,Crop,FLinearColor(.65f,.65f,.65f),BLEND_Opaque);
    Wash(X+Wide*.54f,0,Wide*.46f,H,Dark,0,1);
    Wash(X,H*.61f,Wide,H*.39f,Dark,0,.82f,true);
    if(X>1) Wash(X,0,Wide*.27f,H,Dark,1,0);
    Text(P->bPad?TEXT("D-pad   Choose       A   Begin       B   Return"):TEXT("1 – 3   Choose       Enter   Begin       Esc   Return"),L,Y+684,19,Muted);
}
