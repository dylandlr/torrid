#include "Tide.h"
#include "VeyUI.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
namespace GuildInk
{
    const auto Paper=VeyUI::Bone, Brass=VeyUI::Brass, Teal=VeyUI::Active;
    const auto Light=VeyUI::Paper, Muted=VeyUI::Mute, Dark=VeyUI::Night;
    const auto Stroke=VeyUI::Fade(Brass,.33f), Shade=VeyUI::Fade(VeyUI::Deep,.66f);
    FLinearColor Alpha(FLinearColor C,float A){ C.A=A; return C; }
}



void ATideHUD::OriginCards()
{
    using namespace GuildInk;
    const float Y=H*.5f-355,L=W*.5f-72;
    Rect(0,0,W,H,Alpha(Dark,.78f));
    Wash(L-380,0,450,H,Dark,.22f,.98f);
    Rect(L+70,0,W-L-70,H,Dark);
    float Wide=FMath::Min(L-30,H*.79f);
    float X=L-30-Wide, Crop=.495f*H/Wide;
    DrawTexture(P->Origins,X*Unit,0,Wide*Unit,H*Unit,(P->Selected+.005f)/3,.43f-Crop*.5f,.99f/3,Crop,FLinearColor(.65f,.65f,.65f),BLEND_Opaque);
    Wash(X+Wide*.54f,0,Wide*.46f,H,Dark,0,1);
    Wash(X,H*.61f,Wide,H*.39f,Dark,0,.82f,true);
    if(X>1) Wash(X,0,Wide*.27f,H,Dark,1,0);
    const VeyUI::Instrument Trim{*this,Unit};
    Trim.Brush(L-152,Y-81,1048,850,Alpha(VeyUI::Deep,.76f),-2.f,2);
    Trim.Brush(L-32,Y+100,484,15,FLinearColor(.7f,.055f,.03f),-2.f);
    float MX=0,MY=0;
    bool Mouse=PlayerOwner->GetMousePosition(MX,MY)&&!P->bTest;
    FVector2D Pointer(MX/Unit,MY/Unit);
    bool Moved=(LastMouse-Pointer).SizeSquared()>1;
    LastMouse=Pointer;
    P->ChoiceBounds.Reset();
    P->Hover=INDEX_NONE;
    Text(TEXT("VEY    /    DAY OF THE SALE"),L,Y-7,24,Brass,3);
    Text(TEXT("What is your trade?"),L,Y+20,67,Paper,2);
    Wrap(P->Body,L,Y+130,680,25,Light,2,1.16f);
    const TCHAR* Roles[]={TEXT("City clerk"),TEXT("Canal rigger"),TEXT("Ward medic")};
    Line(L,Y+265,L+694,Y+265,Stroke);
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
        if(Hot) VeyUI::Instrument{*this,Unit}.Selection(L,T,700,114);
        else Line(L+6,T+114,L+692,T+114,Stroke);
        const FLinearColor Inkwell(.006f,.009f,.012f);
        Trim.Icon(i==0?0:i==1?3:8,L+51,T+53,79,1,-9);
        Text(FString::FromInt(i+1),L+105,T+18,24,Hot?VeyUI::Red:Brass,3);
        Text(Roles[i],L+132,T+6,38,Hot?Inkwell:Paper,2);
        Wrap(P->Options[i],L+106,T+59,562,21,Hot?Inkwell:Light,0,1.14f);
    }
    Text(P->bPad?TEXT("D-pad   Choose       A   Begin       B   Return"):TEXT("1 – 3   Choose       Enter   Begin       Esc   Return"),L,Y+684,19,Muted);
}
