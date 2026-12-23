#pragma once

// Which part of a steam gun makes a noise, and when. Plain C++ with no engine types, so Tools/test_gunsound.py can compile it.
// The times come from GunEvents.json through Tools/armoury/gunsound/build.py. SteamPistol.cpp feeds the trackers and UTideAudio plays the cues.
#include "SteamPistol.h"
#include <cstdint>

namespace SteamSound
{
    // Shot and Tail ring out. A new shot cuts Mech. Work, the hands, stops when a reload is given up.
    enum class EGroup:std::uint8_t{Shot,Tail,Mech,Work};
    struct FCue{double At;const char *Name,*Bone;EGroup Group;int Takes;};
    #include "SteamSoundTable.inl"
    struct FList{const FCue* Cues=nullptr;int Count=0;};
    template<int N>constexpr FList List(const FCue(&Of)[N]){return {Of,N};}
    struct FVoice{FList Fire,Dry,Reload,Equip,Holster;};
    inline const FVoice& Voice(bool Rotary)
    {
        static const FVoice Lacquer{List(LacquerFire),List(LacquerDry),List(LacquerReload),List(LacquerEquip),List(LacquerHolster)};
        static const FVoice Capstan{List(CapstanFire),List(CapstanDry),List(CapstanReload),List(CapstanEquip),List(CapstanHolster)};
        return Rotary?Capstan:Lacquer;
    }

    // Walks one list by the clip's own clock. A cue is handed over up to Ahead seconds early with the wait it still needs, so the
    // mixer places it to the sample and a click never moves with the frame rate. A slow frame hands over all it crossed, once each.
    struct FTracker
    {
        static constexpr double Ahead=.05,Grace=.05;
        static constexpr int Most=24;
        FList Now;
        int Next=0;
        std::uint32_t Seed=0x9E3779B9u;
        std::uint8_t Last[Most]={};
        // Start a list at Time. What a clip entered partway has already passed stays silent.
        void Begin(const FList& To,double Time)
        {
            if(To.Cues!=Now.Cues)for(auto& L:Last)L=0;
            Now=To;
            for(Next=0;Next<Now.Count && Now.Cues[Next].At<Time-Grace;)++Next;
        }
        void Stop(){Next=Now.Count;}
        bool Busy()const{return Next<Now.Count;}
        template<class F>void Step(double Time,F&& Play)
        {
            for(;Next<Now.Count && Now.Cues[Next].At<=Time+Ahead;++Next)
            {
                const FCue& C=Now.Cues[Next];
                Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
                // Never the same take twice running. Last holds the take before, 0 for none.
                int Take=1+int(Seed%std::uint32_t(C.Takes));
                if(Take==Last[Next])Take=Take%C.Takes+1;
                Last[Next]=std::uint8_t(Take);
                Play(C,Take,C.At>Time?C.At-Time:0.);
            }
        }
    };
    static_assert(sizeof(CapstanReload)/sizeof(FCue)<=FTracker::Most && sizeof(CapstanFire)/sizeof(FCue)<=FTracker::Most,"FTracker::Last is too short");

    // Follows one gun from what the trial's rules show each frame. To needs Play(cue,take,wait) and Cut(group,fade).
    struct FHands
    {
        FTracker Shots,Work;
        bool Up=false,Busy=false,Clicked=false;
        double Rise=0;
        template<class S>void Halt(S& To,bool All)
        {
            Shots.Stop();Work.Stop();
            To.Cut(EGroup::Mech,.04);To.Cut(EGroup::Work,.04);
            if(All)To.Cut(EGroup::Tail,.2);
        }
        // On: this gun is in hand. Live: the trial is running. Fired, Filled: a round left, or the reload finished, in this frame.
        // Shot: seconds since the last shot. Load: Bell.Load, what is left of the reload.
        template<class S>void Step(S& To,const SteamGun::FGun& Kit,bool Rotary,bool On,bool Live,bool Fired,bool Filled,double Dt,double Shot,double Load)
        {
            const FVoice& V=Voice(Rotary);
            auto Play=[&](const FCue& C,int Take,double Lead){To.Play(C,Take,Lead);};
            if(On!=Up)
            {
                Halt(To,!Live);
                Up=On;
                if(On){Work.Begin(V.Equip,0);Rise=-Dt;Busy=Clicked=false;}
                else if(Live){Work.Begin(V.Holster,0);Work.Step(0,Play);Work.Stop();}
            }
            if(!On)return;
            Rise+=Dt;
            if(Fired)
            {
                To.Cut(EGroup::Mech,.02);To.Cut(EGroup::Work,.02);To.Cut(EGroup::Tail,.35);
                Work.Stop();Shots.Begin(V.Fire,0);
            }
            Shots.Step(Shot,Play);
            const bool Loading=Load>0,Dry=Load>Kit.LoadSeconds();
            const double T=Dry?Kit.LoadSeconds()+Kit.ClickSeconds-Load:SteamGun::ClipTime(Kit,Load);
            if(!Loading && Busy && !Filled)Halt(To,false); // drank, or took another weapon, halfway
            if(Loading && (!Busy || Dry!=Clicked))
            {
                if(Busy)Work.Step(Kit.ClickSeconds,Play); // the end of the dry click, if a slow frame ran past it
                Work.Begin(Dry?V.Dry:V.Reload,T);
            }
            if(Loading)Work.Step(T,Play);
            else if(Filled)Work.Step(Kit.ClipSeconds,Play);
            else if(Work.Now.Cues==V.Equip.Cues)Work.Step(Rise,Play);
            Busy=Loading;Clicked=Dry;
        }
    };
}
