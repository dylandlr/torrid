#pragma once

// When the main character speaks over the steam guns, and which line. Plain C++ with no engine types, so
// Tools/test_baker.py can compile and check it anywhere. Lines, words and levels: Docs/Armoury/BakerLines.md.
//
// Each frame: call Tick(Now,Hurt,Over) and play File(Pick) if Pick.Number is not 0. Tell it what happened with Say()
// and Shot(). Most of the time it answers with silence, which is the point: barks wear out fast.
#include <cstdio>

namespace BakerVoice
{
    enum class EGroup{LacquerDraw,LacquerReload,LacquerDry,LastShot,CapstanDraw,CapstanReload,CapstanDry,LongBurst,Kill,Miss,Effort,Count};
    enum class EEvent{Draw,Reload,Dry,LastShot,LongBurst,Kill,Miss,Clear};
    struct FLines{const char* Name;int Count;double Seconds[6];};
    constexpr FLines Lines[]=
    {
        {"LacquerDraw",2,{3.59,2.52}},
        {"LacquerReload",4,{1.16,1.68,1.25,1.67}},
        {"LacquerDry",2,{0.94,1.58}},
        {"LastShot",1,{1.18}},
        {"CapstanDraw",2,{2.57,3.10}},
        {"CapstanReload",4,{1.58,1.77,1.94,1.28}},
        {"CapstanDry",2,{1.03,0.87}},
        {"LongBurst",2,{1.46,1.32}},
        {"Kill",6,{0.84,0.60,0.88,1.16,1.36,1.60}},
        {"Miss",2,{2.08,0.90}},
        {"Effort",3,{1.21,1.97,2.22}},
    };
    static_assert(sizeof(Lines)/sizeof(Lines[0])==int(EGroup::Count),"one row for each group");
    constexpr double Quiet=8;        // between the end of one spoken line and the start of the next
    constexpr double AfterShot=.35;  // the shot and its first echo are never talked over
    constexpr double Alone=60;       // a group with a single line waits this long before it repeats
    constexpr double BackToAim[]={1.83,2.15}; // from the start of the reload until the gun moves back to the aim

    struct FPick{EGroup Group=EGroup::Count;int Number=0;double Seconds=0;};
    // Out must hold 40 characters.
    inline const char* File(const FPick& P,char* Out)
    {
        std::snprintf(Out,40,"VO_Baker_%s_%02d",Lines[int(P.Group)].Name,P.Number);return Out;
    }

    class FVoice
    {
    public:
        explicit FVoice(unsigned Seed=1):Dice(Seed?Seed:1u){}

        void Shot(double Now){LastShot=Now;}

        // Rotary is true for the Capstan. Now is the same clock as Tick.
        void Say(EEvent Event,bool Rotary,double Now)
        {
            const int Gun=Rotary?1:0;
            FWish W;
            switch(Event)
            {
            case EEvent::Draw:
                if(Drawn[Gun])return;
                W.Group=Rotary?EGroup::CapstanDraw:EGroup::LacquerDraw;W.Rank=5;W.StartBy=Now+1;break;
            // Dry already covers the reload it causes: do not send both.
            case EEvent::Dry:
                W.Group=Rotary?EGroup::CapstanDry:EGroup::LacquerDry;W.Rank=4;W.StartBy=Now+.6;W.EndBy=Now+BackToAim[Gun];
                if(!Chance(3))return;
                break;
            case EEvent::Reload:
                W.Group=Rotary?EGroup::CapstanReload:EGroup::LacquerReload;W.Rank=4;W.StartBy=Now+.6;W.EndBy=Now+BackToAim[Gun];
                if(!Chance(3))
                {
                    // Sometimes just the weight of the hopper.
                    if(!Rotary||!Chance(3))return;
                    W.Group=EGroup::Effort;W.Fixed=2;
                }
                break;
            case EEvent::LongBurst:if(!Chance(2))return;W.Group=EGroup::LongBurst;W.Rank=3;W.StartBy=Now+1;break;
            case EEvent::Clear:if(!Chance(3))return;W.Group=EGroup::Effort;W.Fixed=Chance(2)?3:1;W.Rank=2;W.StartBy=Now+1;break;
            case EEvent::LastShot:if(!Chance(3))return;W.Group=EGroup::LastShot;W.Rank=2;W.StartBy=Now+.6;break;
            case EEvent::Kill:if(!Chance(4))return;W.Group=EGroup::Kill;W.Rank=1;W.StartBy=Now+1.2;break;
            case EEvent::Miss:if(!Chance(5))return;W.Group=EGroup::Miss;W.Rank=0;W.StartBy=Now+.9;break;
            }
            if(Wish.Rank<=W.Rank)Wish=W;
        }

        FPick Tick(double Now,bool Hurt,bool Over)
        {
            if(Hurt||Over){Wish=FWish();return {};}
            if(Wish.Rank<0)return {};
            if(Now>Wish.StartBy){Wish=FWish();return {};}
            if(Now<LastShot+AfterShot||Now<BusyUntil)return {};
            const bool Breath=Wish.Group==EGroup::Effort&&Wish.Fixed!=3; // breaths are not words, so they do not wait for the long gap
            if(!Breath&&Now<WordsUntil+Quiet)return {};
            const int Number=Choose(Wish,Now);
            const FWish W=Wish;Wish=FWish();
            if(!Number)return {};
            FPick P;P.Group=W.Group;P.Number=Number;P.Seconds=Lines[int(W.Group)].Seconds[Number-1];
            if(W.Group==EGroup::LacquerDraw)Drawn[0]=true;
            if(W.Group==EGroup::CapstanDraw)Drawn[1]=true;
            BusyUntil=Now+P.Seconds;
            if(!Breath)WordsUntil=BusyUntil;
            return P;
        }

        // While true, lower the steam and the gun tails by 3 dB. Never the shot or the clicks.
        bool Speaking(double Now)const{return Now<BusyUntil;}

    private:
        struct FWish{EGroup Group=EGroup::Count;int Rank=-1,Fixed=0;double StartBy=0,EndBy=1e18;};
        unsigned Dice;
        double LastShot=-1e9,WordsUntil=-1e9,BusyUntil=-1e9;
        bool Drawn[2]={false,false};
        unsigned Used[int(EGroup::Count)]={};
        int Last[int(EGroup::Count)]={};
        double SoloAt=-1e9;
        FWish Wish;

        unsigned Roll(unsigned N){Dice^=Dice<<13;Dice^=Dice>>17;Dice^=Dice<<5;return (Dice>>8)%N;}
        bool Chance(unsigned OneIn){return Roll(OneIn)==0;}

        // Every line of a group is heard before any comes back, and never the same one twice running.
        int Choose(const FWish& W,double Now)
        {
            if(W.Fixed)return Now+Lines[int(W.Group)].Seconds[W.Fixed-1]<=W.EndBy?W.Fixed:0;
            const int G=int(W.Group),N=Lines[G].Count;
            if(Used[G]==(1u<<N)-1)Used[G]=N>1?1u<<(Last[G]-1):0;
            int Fits[6],Count=0;
            for(int I=0;I<N;I++)if(!(Used[G]>>I&1)&&Now+Lines[G].Seconds[I]<=W.EndBy)Fits[Count++]=I;
            if(!Count||(N==1&&Now<SoloAt+Alone))return 0;
            if(N==1)SoloAt=Now;
            const int I=Fits[Roll(unsigned(Count))];
            Used[G]|=1u<<I;Last[G]=I+1;return I+1;
        }
    };
}
