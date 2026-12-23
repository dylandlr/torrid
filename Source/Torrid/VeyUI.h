// Shared canvas fittings for Torrid. Coordinates follow ATideHUD's logical units.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "VeyPalette.h"
#include "Engine/Texture2D.h"

namespace VeyUI
{
    inline FLinearColor Fade(FLinearColor C,float Opacity){ C.A=Opacity; return C; }

    struct Instrument
    {
        AHUD& HUD;
        float Scale;
        void Line(float X,float Y,float U,float V,FLinearColor Color,float Weight=1) const
        {
            HUD.DrawLine(X*Scale,Y*Scale,U*Scale,V*Scale,Color,FMath::Max(1.f,Weight*Scale));
        }
        void Plate(float X,float Y,float W,float H,FLinearColor C) const
        {
            HUD.DrawRect(C,X*Scale,Y*Scale,W*Scale,H*Scale);
        }
        void Diamond(float X,float Y,float D,FLinearColor C) const
        {
            for(float I:{-1.f,1.f})
            {
                Line(X-D,Y,X,Y+I*D,C,1.5f);
                Line(X+D,Y,X,Y+I*D,C,1.5f);
            }
        }
        // Each region is sampled directly from the original transparent painting.
        // Authored UVs keep the open ends of each brush and the item silhouettes intact.
        static UTexture2D* Texture(int Id);
        void Print(int Id,float X,float Y,float W,float H,float U,float V,float UW,float VH,FLinearColor Color,float Rotation=0) const
        {
            if(auto* Map=Texture(Id); Map && Map->GetResource())
            {
                HUD.DrawTexture(Map,X*Scale,Y*Scale,W*Scale,H*Scale,U,V,UW,VH,Color,
                    BLEND_Translucent,1,false,Rotation,FVector2D(.5f,.5f));
            }
        }
        void Art(int Id,float X,float Y,float W,float H,float Alpha=1) const
        {
            if(Id==3){Print(3,X,Y,W,H,0,0,1,1,Fade(FLinearColor::White,Alpha));return;}
            if(!Texture(Id)){Plate(X,Y,W,H,Fade(Deep,Alpha));return;}
            const float Fit=(Id==0?2048.f/1152:1920.f/1088);
            const float DU=FMath::Min(1.f,W/(H*Fit)),DV=FMath::Min(1.f,H*Fit/W);
            Print(Id,X,Y,W,H,(1-DU)*.5f,(1-DV)*.5f,DU,DV,Fade(FLinearColor::White,Alpha));
        }
        void Icon(int Id,float CX,float CY,float Size,float Alpha=1,float Degrees=0) const
        {
            static const float Bounds[9][4]={
                {25,12,486,493},{511,6,511,493},{1024,4,505,500},
                {12,504,498,487},{512,506,504,491},{1024,503,506,486},
                {15,993,497,535},{512,999,503,531},{1024,992,510,533}
            };
            const auto& UV=Bounds[FMath::Clamp(Id,0,8)];
            Print(4,CX-Size*.5f,CY-Size*.5f,Size,Size,UV[0]/1536,UV[1]/1536,UV[2]/1536,UV[3]/1536,Fade(FLinearColor::White,Alpha),Degrees);
        }
        void Brush(float X,float Y,float W,float H,FLinearColor Color,float Degrees=0,int Variant=0) const
        {
            if(!Texture(5)){Plate(X,Y,W,H,Color);return;}
            const float Top[]={42,396,745},Bottom[]={314,661,1002};
            int Row=FMath::Clamp(Variant,0,2);
            Print(5,X,Y-H*.026f,W,H*1.052f,0,Top[Row]/1024,1,(Bottom[Row]-Top[Row])/1024,Color,Degrees);
        }
        void Case(float X,float Y,float W,float H,float Opacity=.94f) const
        {
            Brush(X-.09f*W,Y-5,W*1.18f,H+10,Fade(Deep,Opacity),-.42f,2);
        }
        void Chart(float X,float Y,float W,float H) const
        {
            Brush(X-.12f*W,Y-14,1.24f*W,H+31,Fade(Deep,.77f),-1);
            Plate(X,Y,W,H,Fade(Steel,.28f));
            for(int I=0;I<=20;++I)
            {
                float T=I*.05f;
                float L=I%5?3:10;
                if(I%5==0 || I%2==0)
                {
                    // Canvas lines ignore opacity, so the faint grid is ruled with thin plates.
                    const float Hair=FMath::Max(1.f,Scale)/Scale;
                    Plate(X+W*T-Hair*.5f,Y,Hair,H,Fade(Bone,I%5?.07f:.16f));
                    Plate(X,Y+H*T-Hair*.5f,W,Hair,Fade(Bone,I%5?.07f:.16f));
                }
                for(float Side:{0.f,1.f})
                {
                    Line(X+W*T,Y+H*Side,X+W*T,Y+H*Side+L*(1-2*Side),Fade(Brass,.69f));
                    Line(X+W*Side,Y+H*T,X+W*Side+L*(1-2*Side),Y+H*T,Fade(Brass,.69f));
                }
            }
        }
        void Selection(float X,float Y,float W,float H) const
        {
            Brush(X-42,Y-1,W+80,H+1,Paper,-.24f,1);
            Brush(X-14,Y+2,16,H-3,FLinearColor(.56f,.044f,.019f),6.f);
        }

        void Seal(float X,float Y,float Size) const
        {
            // Three tide lines below a split compass needle.
            const float S=Size*.01f;
            auto Stroke=[&](float A,float B,float C,float D,FLinearColor Tint,float Weight=1.65f)
            {
                Line(X+S*A,Y+S*B,X+S*C,Y+S*D,Tint,S*Weight);
            };
            auto Arc=[&](float Radius,int A,int B,float Weight)
            {
                for(int I=A;I<B;I+=6)
                {
                    const float R=I*PI/180.f, Q=(I+6)*PI/180.f;
                    Stroke(Radius*FMath::Cos(R),Radius*FMath::Sin(R),Radius*FMath::Cos(Q),Radius*FMath::Sin(Q),Brass,Weight);
                }
            };
            Arc(40,-168,-102,1.6f);Arc(40,-78,-12,1.6f);Arc(40,6,84,1.6f);Arc(40,96,174,1.6f);
            Arc(34,-168,-114,2.8f);Arc(34,-66,-12,2.8f);
            for(float I:{1.f,-1.f})
            {
                Stroke(34*I,0,49*I,0,Brass);
                Stroke(23*I,-25,30*I,-32,Brass);
                Stroke(0,-47,13*I,0,Brass,2);
                Stroke(13*I,0,0,-10,Brass,2);
            }
            Stroke(0,-47,0,-10,Brass,3);
            Diamond(X,Y,4*S,Brass);
            Stroke(0,32,0,49,Brass);
            for(int N=0;N<3;++N)
            {
                const int Half=32-6*N;
                auto Wave=[&](float T){return 6+N*9+3.5f*FMath::Cos(T*PI/Half);};
                for(int I=-Half;I<Half;I+=4) Stroke(I,Wave(I),I+4,Wave(I+4),Active,3);
            }
        }
    };
}
