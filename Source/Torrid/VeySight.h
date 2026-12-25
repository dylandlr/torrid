// Torrid's crosshairs: The Last Drop (the game's own), Still Water and Mended.
// Plain C++ in the HUD's units (the screen is 900 high), 0,0 the exact aim point, Y down. Reasons and numbers: Docs/Crosshair.md.
// Tools/test_vey_sight.py runs it outside Unreal; VeySightCanvas.h puts it on the screen.
#pragma once
#include <cmath>
#include <initializer_list>

namespace VeySight
{
    constexpr double Pi=3.14159265358979323846;
    enum class EKind{Drop,Water,Mended};
    enum class EHeld{None,Lacquer,Capstan,Blade};

    struct FTint{float R,G,B;}; // sRGB, 0 to 1
    constexpr FTint Hex(int V){return {float(V>>16&255)/255.f,float(V>>8&255)/255.f,float(V&255)/255.f};}
    constexpr FTint Black=Hex(0x04080b),White=Hex(0xffffff),Pale=Hex(0xf1e9d6),Stone=Hex(0x9fa9a6),Slate=Hex(0x1c3642);
    constexpr FTint Metal=Hex(0xdfb971),Gold=Hex(0xffc04a),Ember=Hex(0xffa23e),Teal=Hex(0x79d9cf),Green=Hex(0x86ff96),Warn=Hex(0xfb5232);

    inline double Clamp(double X,double A=0,double B=1){return X<A?A:X>B?B:X;}
    inline double Mix(double A,double B,double T){return A+(B-A)*T;}
    inline FTint Mix(FTint A,FTint B,double T){const float U=float(Clamp(T));return {A.R+(B.R-A.R)*U,A.G+(B.G-A.G)*U,A.B+(B.B-A.B)*U};}
    inline double Smooth(double X,double A,double B){X=Clamp((X-A)/(B-A));return X*X*(3-2*X);}

    // What the game knows this frame.
    struct FInput
    {
        EHeld Held=EHeld::None;
        double Ammo=1;             // 0 to 1 of a full load. A gun that never runs out stays at 1
        double Reload=-1;          // 0 to 1 while loading, else below 0
        bool Focus=false;          // a shot now would land
        bool Use=false;            // something here can be used
        bool Calm=false;           // nothing in hand: draw nothing unless there is something to use
        double Speed=0,Turn=0;     // 0 to 1, and -1 (left) to 1 (right)
        // The game's own countdowns and its count. The sight reacts when one goes up.
        double Shot=0,Hit=0,Dry=0;int Kills=0;
    };

    // Points with their share of the mark's width and of its strength.
    struct FPath
    {
        static constexpr int Most=48;
        double X[Most],Y[Most],Wide[Most],Full[Most];int N=0;
        void Add(double U,double V,double W=1,double A=1){if(N<Most){X[N]=U;Y[N]=V;Wide[N]=W;Full[N]=A;++N;}}
        // Taper 1 thins both ends to a brush point.
        void Arc(double R,double From,double To,double CX=0,double CY=0,int Parts=0,double Taper=0,double Flat=1)
        {
            if(!Parts)Parts=int(std::fmax(4.,std::ceil(std::fabs(To-From)/10)));
            for(int I=0;I<=Parts;++I)
            {
                const double T=double(I)/Parts,A=(From+(To-From)*T)*Pi/180;
                Add(CX+R*std::cos(A),CY+R*std::sin(A)*Flat,1-Taper*(1-std::sqrt(std::fmax(0.,1-(2*T-1)*(2*T-1)))));
            }
        }
        void Ring(double R,double CX=0,double CY=0,int Parts=32,double Flat=1)
        {
            for(int I=0;I<Parts;++I)Add(CX+R*std::cos(2*Pi*I/Parts),CY+R*std::sin(2*Pi*I/Parts)*Flat);
        }
        void Turn(double A){const double C=std::cos(A),S=std::sin(A);for(int I=0;I<N;++I){const double U=X[I],V=Y[I];X[I]=U*C-V*S;Y[I]=U*S+V*C;}}
        void Shift(double U,double V){for(int I=0;I<N;++I){X[I]+=U;Y[I]+=V;}}
    };
    // A line of Width, or a filled shape when Width is 0. A shape is filled from its Core, which must see every corner.
    struct FMark
    {
        FPath Path;FTint Ink=Pale,Foot=Pale; // from Ink at (FromX,FromY) to Foot at (ToX,ToY)
        double FromX=0,FromY=0,ToX=0,ToY=0;
        double Width=0,Alpha=1,CoreX=0,CoreY=0;
        bool Shut=false;           // the line meets its own start
        bool Bare=false;           // without the dark halo that keeps a mark readable on snow and sky
        void Shade(FTint A,FTint B,double AX,double AY,double BX,double BY){Ink=A;Foot=B;FromX=AX;FromY=AY;ToX=BX;ToY=BY;}
        void Turn(double A)
        {
            Path.Turn(A);const double C=std::cos(A),S=std::sin(A);
            for(auto* P:{&FromX,&ToX,&CoreX}){double& U=*P;double& V=P==&FromX?FromY:P==&ToX?ToY:CoreY;const double Q=U;U=Q*C-V*S;V=Q*S+V*C;}
        }
        void Shift(double U,double V){Path.Shift(U,V);FromX+=U;ToX+=U;CoreX+=U;FromY+=V;ToY+=V;CoreY+=V;}
    };
    struct FDot{double X,Y;FTint Ink;double A;};
    struct FMarks
    {
        static constexpr int Most=48;
        FMark All[Most];int N=0;
        FMark& Put(FTint Ink,double Width,double Alpha)
        {
            FMark& M=All[N<Most-1?N++:N];M=FMark();M.Ink=M.Foot=Ink;M.Width=Width;M.Alpha=Clamp(Alpha);return M;
        }
    };
    // A damped spring that gives the same motion at any frame rate, when it is stepped by Tick.
    struct FCoil
    {
        double X=0,V=0;
        void Step(double To,double Speed,double Damp,double H){V+=(Speed*Speed*(To-X)-2*Damp*Speed*V)*H;X+=V*H;}
    };

    class FSight
    {
    public:
        static constexpr int MostTriangles=4096; // more than any state needs
        EKind Kind=EKind::Drop;
        double Time=0,Move=0,Use=0,Show=1;
        double Shot=9,Hit=9,Kill=9,Dry=9,Ready=9; // s since each. Ready is the end of a reload
        FCoil Swing,Kick,Aim,Spin,Surf;
        FInput In;

        void Step(double Dt,const FInput& Now)
        {
            Dt=Clamp(Dt,0,.1);
            Time+=Dt;Shot+=Dt;Hit+=Dt;Kill+=Dt;Dry+=Dt;Ready+=Dt;
            if(!Fresh)
            {
                if(Now.Shot>In.Shot+1e-5){Shot=0;Kick.V+=90;Surf.V+=26;Barrel+=72;}
                if(Now.Hit>In.Hit+1e-5)Hit=0;
                if(Now.Kills>In.Kills)Hit=Kill=0;
                if(Now.Dry>In.Dry+1e-5)Dry=0;
                if(Now.Held!=In.Held){Shot=Hit=Kill=Dry=Ready=9;}
                else if(In.Reload>=0&&Now.Reload<0&&Now.Ammo>.99){Ready=0;Surf.V+=18;}
            }
            if(Fresh)Show=Now.Calm&&!Now.Use?0:1;
            Fresh=false;In=Now;
            auto Ease=[Dt](double& A,double B,double S){A+=(B-A)*(1-std::exp(-Dt/S));};
            Ease(Move,Clamp(In.Speed),.12);
            Ease(Use,In.Use?1:0,.06);
            Ease(Show,In.Calm&&!In.Use?0:1,.12);
            const double On=In.Focus&&In.Reload<0&&In.Ammo>0?1:0;
            for(Left+=Dt;Left>=Tick-1e-9;Left-=Tick)
            {
                Swing.V+=(-260*Swing.X-13*Swing.V+Clamp(In.Turn,-1,1)*160)*Tick;Swing.X+=Swing.V*Tick;
                Kick.Step(0,30,.567,Tick);
                Aim.Step(On,On>0?42:26,On>0?.62:1,Tick); // closes with a small snap, lets go softly
                Spin.Step(Barrel,30,.8,Tick);
                Surf.Step(0,17,.16,Tick);                // the brine goes on moving after a shot
            }
        }

        void Marks(FMarks& Out)const
        {
            if(Kind==EKind::Drop)LastDrop(Out);else if(Kind==EKind::Water)StillWater(Out);else MendedRing(Out);
        }

        // Everything as triangles with soft edges, because the canvas has no smoothing of its own. Pixel is the size of one in HUD units.
        template<class FOut> void Draw(double Pixel,FOut&& Out)const
        {
            if(Show<.01)return;
            FMarks M;Marks(M);
            for(int I=0;I<M.N;++I)if(!M.All[I].Bare)Halo(M.All[I],M.All[I].Alpha*Show,Pixel,Out);
            for(int I=0;I<M.N;++I)Ink(M.All[I],M.All[I].Alpha*Show,Pixel,Out);
        }
        bool Gun()const{return In.Held==EHeld::Lacquer||In.Held==EHeld::Capstan;}
        // The gun's own colour says a shot would land, on the last shot too.
        FTint Own()const{return In.Held==EHeld::Capstan?Green:Teal;}
        // What is left in the glass, warmer when that is little.
        FTint Lit()const{return Mix(Own(),Ember,In.Reload<0?1-Smooth(In.Ammo,.2,.36):0);}
    private:
        static constexpr double Tick=1/240.;
        double Left=0,Barrel=0;bool Fresh=true;

        // The one thing every design shares: a clean point where the shot goes. It never moves.
        void Point(FMarks& Out)const
        {
            const double Pop=Hit<.3?std::sin(Pi*std::sqrt(Hit/.3)):0;
            Out.Put(Mix(Pale,Gold,Hit<.3?1:0),0,1).Path.Ring(1.75+.6*Pop,0,0,16);
        }
        double Shake()const{return Dry<.34?2.2*std::sin(Dry*62)*std::pow(1-Dry/.34,1.5):0;}

        // ---------------------------------------------------------------- The Last Drop
        // A glass drop hangs under the point and holds what is left in the gun.
        void LastDrop(FMarks& Out)const
        {
            const bool Knife=In.Held==EHeld::Blade;
            const FTint Lamp=Lit();
            Point(Out);
            if(Shot<.16&&Hit>.45&&Gun())
            {
                const double Q=Shot/.16;auto& M=Out.Put(White,1.2*(1-Q)+.3,.8*(1-Q));M.Path.Ring(3.6+9*std::sqrt(Q),0,0,28);M.Shut=true;
            }
            // Two brush strokes close on the point when a shot would land.
            const double Near=Gun()?Aim.X*(Kill<.42?Smooth(Kill,.2,.42):Hit<.36?Smooth(Hit,.16,.36):1):0;
            if(Near>.02)for(double Side:{0.,180.})Out.Put(Mix(Own(),White,.15),2,Near*1.3).Path.Arc(Mix(13,7,Near),Side-50,Side+50,0,0,12,.85);
            if(Kill<.42)
            {
                // A splash: three drops thrown up in a crown, and they fall.
                const double Q=Kill/.42,Rise=1-(1-Q)*(1-Q)*(1-Q);
                for(int I=-1;I<=1;++I)
                {
                    const double A=(-90+38*I)*Pi/180,R=11+(I?12:15)*Rise,Big=(I?2.3:2.9)*(1-.45*Q);
                    auto& M=Out.Put(Gold,0,1-Q*Q*Q);Bead(M,Big);
                    M.Shade(Mix(Gold,White,.55),Gold,0,-Big,0,Big);
                    M.Turn(A+Pi/2);M.Shift(R*std::cos(A),R*std::sin(A)+7*Q*Q);
                }
                auto& M=Out.Put(Gold,3.2*(1-Q)+.5,1-Q*Q);M.Path.Arc(10+6*std::sqrt(Q),-148,-32,0,0,16,.9);
            }
            else if(Hit<.36)
            {
                // A ring on still water, in three brush strokes.
                const double Q=Hit/.36,Wide=42*(1-Q*.35);
                for(double Side:{-90.,30.,150.})Out.Put(Pale,3.1*(1-Q)+.6,1-Q*Q).Path.Arc(7.5+13*std::sqrt(Q),Side-Wide,Side+Wide,0,0,12,.85);
            }
            if(!Gun()&&Use>.02){Ring(Out);return;}
            if(In.Held==EHeld::None)return;

            const double Low=In.Reload<0&&Gun()&&In.Ammo>.01&&In.Ammo<.2?.035*std::sin(Time*31):0;
            const double Lean=Clamp(Swing.X*.7,-.4,.4)+.10*Move*std::sin(Time*4*Pi)+Low,Push=Shake();
            const double Give=std::fmax(-3.,Kick.X);
            const double Top=8+std::fmax(0.,Give)*.5,Long=Knife?20:15.4+Give*.9,Round=Knife?2.2:std::fmax(3.2,5.2-Give*.35),Belly=Top+Long-Round;
            if(Knife){Dagger(Out,Top,Lean);return;}
            auto Half=[&](double Y)
            {
                if(Y>=Belly)return std::sqrt(std::fmax(0.,Round*Round-(Y-Belly)*(Y-Belly)));
                const double Q=Clamp((Y-Top)/(Belly-Top));return Round*Q*Q*(1.62-.62*Q);
            };
            constexpr int Rows=20;double Row[Rows]; // evenly down the neck, then by angle round the belly
            for(int I=0;I<Rows;++I)Row[I]=I<11?Mix(Top,Belly,I/11.):Belly+Round*std::sin((I-11)/8.*Pi/2);
            FPath Glass;
            for(int I=0;I<Rows;++I)Glass.Add(Half(Row[I]),Row[I],Mix(.55,1.1,Smooth(Row[I],Top,Belly)));
            for(int I=Rows-2;I>0;--I)Glass.Add(-Half(Row[I]),Row[I],Mix(.55,1.1,Smooth(Row[I],Top,Belly)));
            auto Lay=[&](FMark& M){M.Turn(Lean);M.Shift(Push,0);};
            {auto& M=Out.Put(Slate,0,Dry<.34?0:.8);M.Shade(Mix(Slate,Black,.45),Black,0,Top,0,Belly+Round);M.Path=Glass;M.CoreY=Belly;M.Bare=true;Lay(M);}

            const bool Loading=In.Reload>=0;
            const double Level=Loading?Smooth(In.Reload,.12,.96):Clamp(In.Ammo),Foot=Top+Long;
            const double Slop=Clamp(-Swing.X*1.6+Swing.V*.03,-.5,.5),Wave=.3*std::sin(Time*3)+Clamp(Surf.X*1.1,-1.3,1.3);
            // The surface stands where that share of the glass is full, so every shot takes the same amount.
            const double Deep=Long*.84/24;double All=0,Sum=0,Y=Foot;
            for(int I=0;I<24;++I)All+=Half(Foot-(I+.5)*Deep);
            for(int I=0;I<24&&Sum<Level*All-1e-9;++I){const double W=Half(Foot-(I+.5)*Deep),T=Clamp((Level*All-Sum)/std::fmax(1e-9,W));Y-=T*Deep;Sum+=W;}
            if(Level>.01)
            {
                auto Skin=[&](double U){return Y+Slop*U+Wave*std::cos(U*1.1)*std::fmin(1.,Half(Y)/3);};
                auto& M=Out.Put(Lamp,0,1);M.Bare=true;
                const double Calm=.2*(1-Clamp(Aim.X)); // at rest the point comes first, the drop second
                M.Shade(Mix(Mix(Lamp,White,.22),Black,Calm),Mix(Lamp,Black,.42+.5*Calm),0,Y,0,Foot);
                for(int I=-4;I<=4;++I){const double U=Half(Y)*I/4;M.Path.Add(U,Skin(U));}
                for(int I=0;I<Rows;++I)if(Row[I]>Y+.4)M.Path.Add(Half(Row[I]),Row[I]);
                for(int I=Rows-2;I>=0;--I)if(Row[I]>Y+.4)M.Path.Add(-Half(Row[I]),Row[I]);
                M.CoreY=std::fmax(Belly,.5*(Y+Foot));Lay(M);
                // The surface catches the light.
                auto& S=Out.Put(Mix(Lamp,White,.75),1,1);S.Bare=true;
                for(int I=-4;I<=4;++I){const double U=Half(Y)*I/4.6;S.Path.Add(U,Skin(U),1-.04*I*I);}
                Lay(S);
                if(Shot<.5&&Level>.25)for(int I=0;I<2;++I) // two bubbles let go
                {
                    const double Q=Shot/.5,B=Mix(Foot-2.6,Y+1.2,Clamp(Q*(1.25-.3*I)));
                    auto& V=Out.Put(White,0,.8*(1-Q));V.Bare=true;V.Path.Ring(.75-.15*I,(I?1.5:-1.1)+.5*std::sin(Q*9+I),B,10);V.CoreX=(I?1.5:-1.1)+.5*std::sin(Q*9+I);V.CoreY=B;Lay(V);
                }
            }
            const double Bright=Ready<.35?1-Ready/.35:0;
            if(Dry<.34)
            {
                // The empty glass breaks in two along a slanting crack, and the halves slip apart.
                const double Slip=.9*(1-Smooth(Dry,.12,.34));
                int First=0;while(First<Glass.N&&Glass.Y[First]<Belly+1.8)++First;
                int Last=Glass.N-1;while(Last>0&&Glass.Y[Last]<Belly-3.6)--Last;
                for(int Layer:{0,1,2}) // a dark line under each and a pale one on it, or red is lost before lanterns
                {
                    const FTint Glow=Layer>1?Mix(Warn,White,.8):Layer?Warn:Black;const double Thick=Layer>1?.75:Layer?2.4:4.8,Full=Layer?1:.75;
                    auto& L=Out.Put(Glow,Thick,Full);for(int I=First;I<=Last;++I)L.Path.Add(Glass.X[I],Glass.Y[I]);
                    L.Bare=true;L.Shift(-.5*Slip,Slip);Lay(L);
                    auto& U=Out.Put(Glow,Thick,Full);for(int I=Last+1;I<Glass.N+First;++I)U.Path.Add(Glass.X[I%Glass.N],Glass.Y[I%Glass.N]);
                    U.Bare=true;U.Shift(.5*Slip,-.6*Slip);Lay(U);
                }
            }
            else
            {
                auto& M=Out.Put(Pale,1.35+1.1*Bright,Level>.01?1:.88);M.Path=Glass;M.Shut=true;
                M.Shade(Mix(Pale,White,Bright),Mix(Mix(Pale,Lamp,.35),White,Bright),0,Top,0,Foot);Lay(M);
            }
            if(Ready<.34)
            {
                // Full: one ring leaves the glass.
                const double Q=Ready/.34;auto& M=Out.Put(Mix(Lamp,White,.6),2.2*(1-Q)+.4,1-Q*Q);M.Shut=true;M.Path.Ring(Round+1.5+6*std::sqrt(Q),0,Belly,28);Lay(M);
            }
            // The glint that makes it glass.
            {auto& M=Out.Put(White,1.15,.9);M.Bare=true;M.Path.Arc(Round-2,168,232,0,Belly,8,.8);if(Dry<.34)M.Alpha=0;Lay(M);}
            if(Loading&&In.Reload<.93)
            {
                // Filled drop by drop.
                const double Q=std::fmod(In.Reload*5,1.),At=Mix(Top+3.5,Y-.8,Q*Q);
                if(At>Top+3.2){auto& M=Out.Put(Mix(Lamp,White,.3),0,Clamp(Q*6));M.Bare=true;Bead(M,1.25);M.Shift(0,At);Lay(M);}
            }
        }
        // A small falling drop, its point up.
        static void Bead(FMark& M,double R)
        {
            M.Path.Add(0,-R*2.3);
            for(int I=0;I<=10;++I){const double A=(-28+236*I/10.)*Pi/180;M.Path.Add(R*std::cos(A),R*std::sin(A));}
        }
        // Mended's own blade: two faces, and gold where it was broken.
        void Dagger(FMarks& Out,double Top,double Lean)const
        {
            const double Cut=Shot<.4?-1.1*std::exp(-Shot*9)*std::sin(std::fmin(1.,Shot/.05)*Pi/2):0,Tip=Top,End=Top+22,Wide=3.3;
            for(int Side:{-1,1})
            {
                auto& M=Out.Put(Pale,0,1);
                M.Shade(Side<0?White:Stone,Side<0?Pale:Mix(Stone,Slate,.35),0,Tip,0,End);
                M.Path.Add(0,Tip);M.Path.Add(Side*Wide*.62,Tip+6);M.Path.Add(Side*Wide,Tip+13.5);M.Path.Add(Side*Wide*.35,End-1.2);M.Path.Add(0,End);
                M.CoreX=Side*Wide*.3;M.CoreY=Tip+12.5;M.Turn(Lean+Cut);
            }
            auto& M=Out.Put(Gold,.95,1);M.Bare=true;
            M.Path.Add(-1.9,Tip+9.2);M.Path.Add(-.3,Tip+11.2);M.Path.Add(.2,Tip+12.9);M.Path.Add(2.1,Tip+14.6);M.Turn(Lean+Cut);
        }
        // Something here can be used: a brass ring opens round the point and breathes.
        void Ring(FMarks& Out)const
        {
            const double R=Mix(2.5,7.2,Use)+.35*std::sin(Time*3.2)*Use;
            auto& M=Out.Put(Metal,1.7,Use);M.Shut=true;M.Path.Ring(R);M.Shade(Mix(Metal,White,.85),Metal,-R*.5,-R,R*.5,R);
        }

        // ---------------------------------------------------------------- Still Water
        // The needle of the game's seal under a waterline. The water lies flat when a shot would land, and its swells are the load.
        void StillWater(FMarks& Out)const
        {
            const double On=Gun()?Clamp(Aim.X,0,1.15):0,Lean=Swing.X*.28,Push=Shake();
            const FTint Lamp=Own(),Face=Mix(Pale,Lamp,Clamp(On*1.4-.3));
            Point(Out);
            // Rings lie on the water, so they are seen from the side. A hit makes one, a kill a wide gold pair.
            auto Lap=[&](double T,double Over,double Near,double Reach,double Thick,FTint Tint)
            {
                if(T<=0||T>=Over)return;
                const double Q=T/Over,R=Near+Reach*(1-(1-Q)*(1-Q));
                for(double Side:{0.,180.})Out.Put(Tint,Thick*(1-Q)+.5,1-Q*Q).Path.Arc(R,Side-78,Side+78,0,0,20,.75,.42);
            };
            const bool Down=Kill<.45;
            if(Down)Lap(Kill+.02,.45,15,13,2.7,Gold);
            if(!Gun()&&Use>.02)
            {
                for(double Side:{0.,180.}){auto& M=Out.Put(Metal,2.1,Use);M.Path.Arc(Mix(3,7.4,Use)+.3*std::sin(Time*3.2),Side-52,Side+52,0,0,12,.8);M.Shade(Mix(Metal,White,.85),Metal,0,-7,0,7);}
                return;
            }
            if(In.Held==EHeld::None)return;

            const double Give=std::fmax(0.,Kick.X),Open=Hit<.4&&!Down?3.9*Smooth(Hit,-.01,.03)*(1-Smooth(Hit,.05,.4)):0,Y=6.2+Give*.8;
            const double Gild=Hit<.4?1-Smooth(Hit,.15,.4):0;
            if(Gun()&&In.Ammo<.01&&In.Reload<0&&Gild<=0)
            {
                // Nothing left: only the needle's outline.
                auto& M=Out.Put(Dry<.34?Warn:Pale,2,1);M.Shut=true;
                M.Path.Add(0,Y);M.Path.Add(4.7,Y+14.6);M.Path.Add(0,Y+11);M.Path.Add(-4.7,Y+14.6);M.Turn(Lean);M.Shift(Push,0);
            }
            else for(int Side:{-1,1})
            {
                if(Gild>0)
                {
                    auto& B=Out.Put(Black,3.4,.7*Gild);B.Shut=B.Bare=true; // gold is lost before lanterns without it
                    B.Path.Add(Side*Open,Y);B.Path.Add(Side*(Open+4.7),Y+14.6);B.Path.Add(Side*Open,Y+11);B.Turn(Lean);B.Shift(Push,0);
                }
                auto& M=Out.Put(Pale,0,1);
                const FTint Shine=Side<0?White:Mix(Mix(Stone,Slate,.55),Lamp,On),Deep=Side<0?Mix(Pale,Stone,.35):Mix(Slate,Mix(Lamp,Black,.35),On);
                M.Shade(Mix(Shine,Gold,Gild),Mix(Deep,Mix(Gold,Black,Side<0?0:.3),Gild),0,Y,0,Y+16);
                const double U=Side*Open;
                M.Path.Add(U,Y);M.Path.Add(U+Side*4.7,Y+14.6);M.Path.Add(U,Y+11);
                M.CoreX=U+Side*1.4;M.CoreY=Y+9.2;M.Turn(Lean);M.Shift(Push,0);
                auto& E=Out.Put(Mix(White,Gold,Gild),.8,.95);E.Bare=true; // the lit edge
                E.Path.Add(U,Y+.4,.6);E.Path.Add(U+Side*4.6,Y+14.4,1);E.Path.Add(U+Side*.2,Y+11,.7);E.Turn(Lean);E.Shift(Push,0);
            }
            if(In.Held==EHeld::Blade)
            {
                const double Cut=Shot<.35?std::sin(Pi*std::sqrt(Shot/.35)):0;
                for(int Side:{-1,1}){auto& M=Out.Put(Pale,0,1);M.Shade(White,Stone,0,-2,0,1.4);const double A=5.5+3*Cut,B=22+7*Cut;
                    M.Path.Add(Side*A,.9);M.Path.Add(Side*(A+5),1.1);M.Path.Add(Side*B,-2.9);M.Path.Add(Side*(A+6),-1.4);M.CoreX=Side*(A+5);M.CoreY=-.1;}
                return;
            }
            const bool Loading=In.Reload>=0;
            const double Fill=Loading?Smooth(In.Reload,.1,.97):Clamp(In.Ammo); // the far water goes first
            const double Rough=Clamp(1-On)*(.65+1.15*Move)+std::fabs(Clamp(Surf.X*1.1,-1.7,1.7)),Run=Time*(3.2+4*Move),Bright=Ready<.35?1-Ready/.35:0;
            const double From=6.4-.5*On,Long=17;
            const FTint Sheen=Gun()&&!Loading&&In.Ammo<.36?Mix(Lit(),Lamp,Clamp(On)):Face;
            const double Snap=Dry<.34?1-Smooth(Dry,.12,.34):0,Quiet=Down?Smooth(Kill,.12,.28):1;
            if(Quiet>.02)for(int Side:{-1,1})
            {
                auto Sea=[&](double Q){return Rough*1.25*std::sin(Q*Pi/7.4-Run)*Smooth(Q,-.5,6)*Mix(1,.75,Q/Long)+Side*Swing.X*.16*(From+Q)+.55*Snap*Q;};
                // One stroke of water each way, as long as the load. A bead stands where a full one ends.
                {auto& M=Out.Put(Dry<.34?Warn:Fill>.985?Sheen:Stone,0,Quiet);M.Path.Ring(1.25,0,0,12);M.Shift(Side*(From+Long+2.4)+Push,Sea(Long+2.4));}
                if(Ready<.4)
                {
                    // Full again: the beads ring out.
                    const double Q=Ready/.4;auto& B=Out.Put(Mix(Lamp,White,.6),1.5*(1-Q)+.4,1-Q*Q);B.Shut=true;B.Path.Ring(2+2.6*std::sqrt(Q),0,0,24);
                    B.Shift(Side*(From+Long+2.4),Sea(Long+2.4));
                }
                if(Dry>=.34&&Fill>.01&&Fill<.97)
                {
                    // A thin line on to the bead: how much is missing, and something to see when little is left.
                    auto& T=Out.Put(Stone,.9,.7*Quiet);
                    for(int K=0;K<=12;++K){const double Q=Mix(Long*Fill+1.6,Long+.4,K/12.);T.Path.Add(Side*(From+Q)+Push,Sea(Q));}
                }
                const double Low=Loading?0:1-Smooth(Fill,.2,.36);
                const double Reach=Dry<.34?Long*.62:Fill>.01?std::fmax(Long*Fill,3.2):0;
                if(Reach<.6)continue;
                constexpr int Parts=20;
                auto& M=Out.Put(Dry<.34?Warn:Sheen,2.9+.9*Bright+Low,Quiet);
                for(int K=0;K<=Parts;++K){const double Q=Reach*K/Parts;M.Path.Add(Side*(From+Q),Sea(Q),Mix(1,.42,Q/Long));}
                M.Path.Shift(Push,0);
                if(Dry>=.34)M.Shade(Mix(Sheen,White,.7+Bright),Mix(Mix(Sheen,Black,.22),White,Bright),0,-1.5,0,1.5);
            }
        }

        // ---------------------------------------------------------------- Mended
        // A broken ring, repaired with gold like the Black Lacquer. A shot costs a piece, a reload puts it back.
        static double Rough(int K){const double S=std::sin(K*12.9898+4.1)*43758.5453;return S-std::floor(S);}
        void MendedRing(FMarks& Out)const
        {
            static constexpr double Six[]={-98,-41,17,79,139,203,262},Five[]={-92,-18,53,124,197,268};
            const double On=Gun()?Clamp(Aim.X,0,1.15):0;
            const FTint Lamp=Own();
            Point(Out);
            if(!Gun()&&Use>.02)
            {
                for(int K=0;K<2;++K){auto& M=Out.Put(Metal,0,Use);Piece(M,6+1.2*(1-Use),8.5+1.2*(1-Use),K?22:198,K?160:338,K);M.Shade(Mix(Metal,White,.85),Metal,-5,-8,5,8);}
                return;
            }
            if(In.Held==EHeld::None)return;
            if(In.Held==EHeld::Blade)
            {
                const double Cut=Shot<.5?-1.4*std::exp(-Shot*8)*std::sin(std::fmin(1.,Shot/.05)*Pi/2):0;
                for(int K=0;K<2;++K)
                {
                    // Two curved blades chase each other round the point.
                    auto& M=Out.Put(Pale,3.6,1);M.Path.Arc(13.2,-86,6,0,0,16,.97);
                    M.Turn(K*Pi+Cut+Swing.X*.4);M.Shade(White,Mix(Stone,Slate,.1),-10,-12,10,12);
                    auto& G=Out.Put(Gold,1,1);G.Bare=true;G.Path.Add(8.7,-7.6,.7);G.Path.Add(9.9,-8);G.Path.Add(10.2,-9.1);G.Path.Add(11.4,-9.7,.7);G.Turn(K*Pi+Cut+Swing.X*.4);
                }
                Cracks(Out,16);return;
            }
            const bool Drum=In.Held==EHeld::Capstan,Loading=In.Reload>=0;
            const int N=Drum?5:6;const double* At=Drum?Five:Six;
            const double Load=(Loading?Clamp((In.Reload-.1)/.86):Clamp(In.Ammo))*N,Gone=N-Load,Whirl=(Drum?std::fmod(Spin.X,360.):0)+Swing.X*16;
            const double Loose=Clamp(1-On)*(.75+1.1*Move)+std::fmax(0.,Kick.X)*1.05,In0=Mix(11.2,8.4,On),Out0=Mix(14.4,11.7,On),Push=Shake();
            const double Bright=Ready<.4?1-Ready/.4:0,Gild=std::fmax(Kill<.36?1-Smooth(Kill,.12,.36):0,0.);
            const double Veil=Kill<.36?Smooth(Kill,.1,.26):1; // on a kill the gold arcs stand alone
            auto Have=[&](int I){return Clamp(I+1-Gone);};
            double SX[6]={},SY[6]={};
            for(int I=0;I<N;++I)
            {
                const double A=At[I]+Whirl+3,B=At[I+1]+Whirl-3,Mid=.5*(A+B)*Pi/180,Whole=Have(I);
                double Far=Loose*(.55+.7*Rough(I))+.22*std::sin(Time*2.1+I*2.4)*(1-On),Tilt=Loose*(Rough(I+7)-.5)*5;
                const bool Coming=Loading&&Whole>0&&Whole<1;
                if(Coming){const double Q=1-Whole;Far+=11*Q*Q;Tilt+=40*Q*Q;}
                const double X=Far*std::cos(Mid)+Push,Y=Far*std::sin(Mid);SX[I]=X;SY[I]=Y;
                const double Part=Drum&&!Loading?Whole:1;
                if(Whole<.98&&!Coming){auto& M=Out.Put(Dry<.34?Warn:Mix(Stone,Pale,.3),Dry<.34?2.4:1.4,Dry<.34?1:.9*Veil);const double Off=Dry<.34?2.8*(1-Smooth(Dry,.12,.34)):0,Skew=Off*(I%2?4:-4);
                    M.Path.Arc(.5*(In0+Out0),A+3+Skew,B-3+Skew,Push+Off*std::cos(Mid)*(I%2?1.3:.2),Off*std::sin(Mid)*(I%2?1.3:.2),8,.5);} // the empty places jump apart
                if(Whole*(Coming?9:1)>(Drum?.28:.02))
                {
                    const FTint Face=Mix(Mix(Pale,Lamp,Clamp(On*1.3-.2)*.85),Mix(Lit(),Lamp,Clamp(On)),In.Ammo<.36&&!Loading?1:0),Clay=Mix(Face,Gold,Gild);
                    const double Lift=.5*(1-std::sin(Mid+.6)); // light from the upper left
                    auto& M=Out.Put(Clay,0,(Coming?Clamp(Whole*3):1)*Veil);Piece(M,In0,Out0,A+Tilt,Mix(A,B,Part)+Tilt,I);M.Path.Shift(X,Y);M.CoreX+=X;M.CoreY+=Y;
                    const double C=std::cos(Mid),S=std::sin(Mid);
                    M.Shade(Mix(Clay,White,.35+.4*Lift+Bright),Mix(Mix(Clay,Slate,.42-.2*Lift),White,Bright),X+C*Out0,Y+S*Out0,X+C*In0,Y+S*In0);
                    if(Part>.5){auto& E=Out.Put(White,.7,(.55+.4*Lift)*Veil);E.Bare=true;E.Path.Arc(Out0-.35,A+Tilt+3,Mix(A,B,Part)+Tilt-3,X,Y,8,.9);}
                }
            }
            // Gold in the joints: drawn tight and bright when a shot would land.
            for(int I=0;I<N;++I)
            {
                const int J=(I+N-1)%N;
                if(Have(I)<.98||Have(J)<(Drum?.98:.98))continue;
                const double A=At[I]+Whirl,Heat=std::fmax(On,std::fmax(Bright,Gild)),X=.5*(SX[I]+SX[J]),Y=.5*(SY[I]+SY[J]),Zig=I%2?5:-5;
                auto P=[&](FPath& Q,double R,double D,double W){Q.Add(X+R*std::cos((A+D)*Pi/180),Y+R*std::sin((A+D)*Pi/180),W);};
                auto& M=Out.Put(Mix(Mix(Gold,Ember,.45),Mix(Gold,White,.4),Heat),2.1,Veil);M.Bare=Heat<.5;
                P(M.Path,In0-.4-1.1*Clamp(On),-Zig*.5,.55);P(M.Path,Out0+.4,Zig*.5,1); // on target they point at the middle
            }
            if(Ready<.24){const double Q=Ready/.24;auto& M=Out.Put(White,1.2*(1-Q)+.3,.85*(1-Q*Q));M.Shut=true;M.Path.Ring(Out0+2.5+5*std::sqrt(Q),0,0,36);}
            Cracks(Out,Out0);
        }
        // An uneven piece of a plate.
        static void Piece(FMark& M,double In0,double Out0,double A,double B,int K)
        {
            constexpr int Parts=7;
            for(int I=0;I<=Parts;++I){const double T=(A+(B-A)*I/Parts)*Pi/180;M.Path.Add(Out0*std::cos(T),Out0*std::sin(T));}
            const double C=B-(K%2?5:1.5),D=A+(K%2?1.5:5);
            for(int I=0;I<=Parts;++I){const double T=(C+(D-C)*I/Parts)*Pi/180,R=In0;M.Path.Add(R*std::cos(T),R*std::sin(T));}
            // Pieces are short, so the middle of the plate sees every corner nearly enough.
            const double Mid=.5*(A+B)*Pi/180;M.CoreX=.5*(In0+Out0)*std::cos(Mid);M.CoreY=.5*(In0+Out0)*std::sin(Mid);
        }
        // A hit cracks outward in gold.
        void Cracks(FMarks& Out,double R)const
        {
            if(Hit>=.42)return;
            const double Q=Hit/.42,Grow=1-std::pow(1-Clamp(Q/.35),3),A=1-Smooth(Q,.5,1);const bool Down=Kill<.45;
            if(Down)
            {
                const double U=Kill/.45;
                for(int I=0;I<3;++I)Out.Put(Gold,3.8*(1-U)+.5,1-U*U).Path.Arc(R+2.5+10*std::sqrt(U),-90+120*I-42,-90+120*I+42,0,0,12,.9);
                return;
            }
            for(int I=0;I<4;++I)
            {
                // Four even cracks, broad at the ring, with one small break in each.
                const double Long=9.5*Grow,W=(45+90*I)*Pi/180,Bend=.4*(I%2?1:-1);
                auto& M=Out.Put(Gold,3,A);const double C=std::cos(W),S=std::sin(W);
                M.Shade(Mix(Gold,White,.6),Gold,C*R,S*R,C*(R+Long),S*(R+Long));
                auto P=[&](double Far,double Off,double Wide){M.Path.Add((R+1.6+Far)*C-Off*S,(R+1.6+Far)*S+Off*C,Wide);};
                P(0,0,1);P(Long*.42,Bend,.8);P(Long*.5,-Bend*.6,.75);P(Long,0,.15);
            }
        }

        // ---------------------------------------------------------------- Drawing
        // Which way is out at a corner, long enough to keep the width of both sides.
        static void Outward(const FPath& P,int I,bool Shut,double& NX,double& NY)
        {
            double SX=0,SY=0,FX=0,FY=0;int Found=0;
            for(int Side=0;Side<2;++Side)
            {
                int A=I-1+Side,B=I+Side;
                if(Shut){A=(A+P.N)%P.N;B%=P.N;}else if(A<0||B>=P.N)continue;
                const double DX=P.X[B]-P.X[A],DY=P.Y[B]-P.Y[A],L=std::hypot(DX,DY);
                if(L<1e-6)continue;
                FX=DY/L;FY=-DX/L;SX+=FX;SY+=FY;++Found;
            }
            const double L=std::hypot(SX,SY);
            if(!Found||L<1e-6){NX=FX;NY=FY;return;}
            const double Reach=std::fmin(Found/L,1.6); // 1 over the cosine of half the bend
            NX=SX/L*Reach;NY=SY/L*Reach;
        }
        static FTint Tint(const FMark& M,double X,double Y)
        {
            const double DX=M.ToX-M.FromX,DY=M.ToY-M.FromY,L=DX*DX+DY*DY;
            return L<1e-9?M.Ink:Mix(M.Ink,M.Foot,((X-M.FromX)*DX+(Y-M.FromY)*DY)/L);
        }
        template<class FOut> static void Quad(const FDot& A,const FDot& B,const FDot& C,const FDot& D,FOut&& Out)
        {
            if(A.A+B.A+C.A+D.A<=.003)return;
            Out(A,B,C);Out(A,C,D);
        }
        // Rails along a path, joined by quads. Rail(I,K,Off,A) says how far out rail K lies at point I, and how strong it is there.
        template<int Rails,class FRail,class FInk,class FOut> static void Weave(const FPath& P,bool Shut,FRail&& Rail,FInk&& Colour,FOut&& Out)
        {
            FDot Last[Rails]={},First[Rails]={},Here[Rails]={};
            for(int I=0;I<P.N+(Shut?1:0);++I)
            {
                if(I==P.N)for(int K=0;K<Rails;++K)Here[K]=First[K];
                else
                {
                    double NX,NY;Outward(P,I,Shut,NX,NY);
                    for(int K=0;K<Rails;++K)
                    {
                        double Off=0,A=0;Rail(I,K,Off,A);
                        FDot& D=Here[K];D.X=P.X[I]+NX*Off;D.Y=P.Y[I]+NY*Off;D.A=A;D.Ink=Colour(D.X,D.Y);
                    }
                }
                if(I)for(int K=0;K+1<Rails;++K)Quad(Last[K],Last[K+1],Here[K+1],Here[K],Out);
                for(int K=0;K<Rails;++K){if(!I)First[K]=Here[K];Last[K]=Here[K];}
            }
        }
        // The same line with both ends carried on by Cap, faded over Fade.
        static FPath Ends(const FPath& P,double Cap,double Fade)
        {
            FPath Q;const int E=P.N-1;
            auto End=[&](int A,int B,double D,double Full)
            {
                const double L=std::fmax(1e-6,std::hypot(P.X[A]-P.X[B],P.Y[A]-P.Y[B]));
                Q.Add(P.X[A]+(P.X[A]-P.X[B])/L*D,P.Y[A]+(P.Y[A]-P.Y[B])/L*D,P.Wide[A],Full*P.Full[A]);
            };
            End(0,1,Cap+Fade,0);End(0,1,Cap,1);
            for(int I=1;I<E;++I)Q.Add(P.X[I],P.Y[I],P.Wide[I],P.Full[I]);
            End(E,E-1,Cap,1);End(E,E-1,Cap+Fade,0);
            return Q;
        }
        static double Around(const FPath& P)
        {
            double Area=0;for(int I=0;I<P.N;++I){const int J=(I+1)%P.N;Area+=P.X[I]*P.Y[J]-P.X[J]*P.Y[I];}
            return Area<0?-1:1;
        }
        template<class FOut> static void Fan(const FMark& M,double Way,double Off,double Alpha,FTint Dark,bool Shaded,FOut&& Out)
        {
            const FPath& P=M.Path;FDot Last={},First={};
            const FDot Core={M.CoreX,M.CoreY,Shaded?Dark:Tint(M,M.CoreX,M.CoreY),Alpha};
            for(int I=0;I<=P.N;++I)
            {
                FDot D=First;
                if(I<P.N){double NX,NY;Outward(P,I,true,NX,NY);D.X=P.X[I]+NX*Way*Off;D.Y=P.Y[I]+NY*Way*Off;D.A=Alpha;D.Ink=Shaded?Dark:Tint(M,D.X,D.Y);}
                if(I)Out(Core,Last,D);else First=D;
                Last=D;
            }
        }
        // The dark halo: firm next to the mark, gone within 3 units.
        template<class FOut> static void Halo(const FMark& M,double Alpha,double Pixel,FOut&& Out)
        {
            static constexpr double Far[]={.7,1.6,3.1},Dim[]={.8,.18,0};
            auto Dark=[](double,double){return Black;};
            if(M.Width>0)
            {
                if(M.Path.N<2)return;
                const FPath P=M.Shut?M.Path:Ends(M.Path,.4,1.4);
                const double Thin=std::fmin(1.,M.Width*M.Width/1.4);
                Weave<6>(P,M.Shut,[&](int I,int K,double& Off,double& A)
                {
                    const int E=K<3?2-K:K-3;Off=(K<3?-1:1)*(.5*M.Width*P.Wide[I]+Far[E]);A=Alpha*Thin*Dim[E]*P.Full[I];
                },Dark,Out);
            }
            else if(M.Path.N>2)
            {
                const double Way=Around(M.Path);
                Fan(M,Way,Far[0],Alpha*Dim[0],Black,true,Out);
                Weave<3>(M.Path,true,[&](int,int K,double& Off,double& A){Off=Way*Far[K];A=Alpha*Dim[K];},Dark,Out);
            }
            (void)Pixel;
        }
        template<class FOut> static void Ink(const FMark& M,double Alpha,double Pixel,FOut&& Out)
        {
            auto Colour=[&](double X,double Y){return Tint(M,X,Y);};
            if(M.Width>0)
            {
                if(M.Path.N<2)return;
                const FPath P=M.Shut?M.Path:Ends(M.Path,-.5*Pixel,Pixel);
                Weave<4>(P,M.Shut,[&](int I,int K,double& Off,double& A)
                {
                    // Thinner than a pixel is drawn as a fainter pixel.
                    const double W=M.Width*P.Wide[I],Seen=std::fmax(W,Pixel);
                    Off=(K<2?-1:1)*(K==0||K==3?.5*(Seen+Pixel):.5*(Seen-Pixel));A=K==0||K==3?0:Alpha*P.Full[I]*W/Seen;
                },Colour,Out);
            }
            else if(M.Path.N>2)
            {
                const double Way=Around(M.Path);
                Fan(M,Way,-.5*Pixel,Alpha,Black,false,Out);
                Weave<2>(M.Path,true,[&](int,int K,double& Off,double& A){Off=Way*(K-.5)*Pixel;A=K?0:Alpha;},Colour,Out);
            }
        }
    };
}
