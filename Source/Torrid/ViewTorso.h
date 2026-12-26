#pragma once

// The player's shoulders in first person, and the arm that hangs from each of them.
// The shoulders are joints of the torso and stay on it. A pose says where the hand is; the elbow follows from both.
// Plain C++ with no engine types, so the bare hands, the guns, the tests and the Blender previews share one arm.
//
// The eye's own frame, in centimetres and degrees: X ahead, Y right, Z up. The reasons are in Docs/ViewHands.md.
#include <cmath>

namespace ViewTorso
{
    struct FAt
    {
        double X=0,Y=0,Z=0;
        FAt operator+(const FAt& B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
        FAt operator-(const FAt& B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
        FAt operator*(double K)const{return {X*K,Y*K,Z*K};}
        double Dot(const FAt& B)const{return X*B.X+Y*B.Y+Z*B.Z;}
        FAt Cross(const FAt& B)const{return {Y*B.Z-Z*B.Y,Z*B.X-X*B.Z,X*B.Y-Y*B.X};}
        double Size()const{return std::sqrt(Dot(*this));}
        FAt Unit()const{const double L=Size();return L>1e-9?*this*(1/L):FAt{};}
    };
    // Where the shoulder joints are, seen from the eye. Oakum's body rig has them 19 cm out, 23 cm below his eyes and 9.4 cm behind them.
    constexpr double Behind=9.4,Beside=19,Below=23;
    constexpr double Upper=28.178,Fore=27; // cm, the bones of the first-person arms
    constexpr double Easy=48,Most=54;      // cm from shoulder to wrist: up to Easy the shoulder rests, and the arm never passes Most
    constexpr double Fold=40,Lean=25;      // degrees a wrist goes towards the palm or the back of the hand, and towards the thumb or the little finger. As in WristTwist.inl
    constexpr double Forward=7;            // cm that a shoulder comes forward for a long reach. Past that the hand stays nearer

    inline FAt Joint(bool Right){return {-Behind,Right?Beside:-Beside,-Below};}
    // The same joint when the body moves it: a collarbone goes some way with its hand, forward in a reach or a stride and up in a raised arm.
    inline FAt Carried(bool Right,const FAt& Wrist)
    {
        FAt At=Joint(Right);
        At.X+=3*std::tanh(.12*(Wrist.X-27)/3);At.Z+=1.25+1.25*std::tanh((Wrist.Z+4)/9);
        return At;
    }

    struct FArm
    {
        FAt Shoulder,Elbow,Wrist;
        FAt Along,Palm;  // the hand after it has given way to the forearm: where its wrist would be straight, and out of its palm
        FAt Hinge;       // the elbow's axis. In the bind pose it points to the player's right on both arms
        double Roll=0;   // degrees from palm up, positive as the palm turns inward and down. A real forearm has about 0 to 170
        double Bend=0;   // degrees at the wrist
        double Strain=0; // the same as a share of what a wrist can do. Above 1 the pose asks too much
        double Slid=0;   // cm that the shoulder came forward to reach
        // The part of the roll that the forearm bone takes itself. The twist bones share out the rest, and the sleeve is checked to 45.
        double Rolled()const{return std::fmin(45.,.3*Roll);}
    };
    // One arm for a hand that stays exactly as it is. Hand is the wrist joint. Along is where the forearm would point if the wrist
    // were straight, Palm points out of the palm.
    inline FArm Hang(bool Right,const FAt& Rest,const FAt& Hand,const FAt& Along,const FAt& Palm)
    {
        const double S=Right?1:-1;
        FArm A;
        A.Shoulder=Rest;A.Wrist=Hand;A.Along=Along;A.Palm=Palm;
        FAt Line=Hand-Rest;
        double Far=Line.Size();
        if(Far<1e-6){Line={1,0,0};Far=1e-6;}
        const FAt Dir=Line*(1/Far);
        if(Far>Easy)
        {
            const double Give=Most-Easy,Kept=Easy+Give*std::tanh((Far-Easy)/Give);
            const double Short=Far-Kept;
            A.Slid=Forward*std::tanh(Short/Forward);A.Shoulder=Rest+Dir*A.Slid;A.Wrist=A.Shoulder+Dir*Kept;Far=Kept;
        }
        // The elbow can be anywhere on a circle about the line from shoulder to wrist. It hangs down and out,
        // and gives way towards the side that keeps the wrist straight.
        const double Reach=std::fmax(Far,Upper-Fore+4),In=(Reach*Reach+Upper*Upper-Fore*Fore)/(2*Reach);
        const double Off=std::sqrt(std::fmax(0.,Upper*Upper-In*In));
        const FAt Droop=FAt{-.25,.45*S,-1}.Unit(),Want=Droop*.6-Along.Unit();
        FAt Out=(Want-Dir*Want.Dot(Dir)).Unit();
        auto Set=[&]
        {
            A.Elbow=A.Shoulder+Dir*In+Out*Off;
            const FAt F=(A.Wrist-A.Elbow).Unit();
            A.Hinge=F.Cross(Dir).Unit();
            A.Roll=std::atan2(-S*Palm.Dot(A.Hinge),Palm.Dot(F.Cross(A.Hinge)))*57.29577951308232;
            if(A.Roll<-95)A.Roll+=360;
            return F;
        };
        Set();
        // A forearm turns only so far. Past that the upper arm rolls in its socket, which swings the elbow out or in.
        const double Past=A.Roll>140?A.Roll-140:A.Roll<20?A.Roll-20:0;
        const double Swing=S*45*std::tanh(Past*.8/45)/57.29577951308232;
        Out=Out*std::cos(Swing)+Dir.Cross(Out)*std::sin(Swing);
        const FAt F=Set(),H=Along.Unit(),N=Palm.Unit();
        const double Cosine=F.Dot(H),P=F.Dot(N),Q=F.Dot(H.Cross(N)),Sine=std::sqrt(P*P+Q*Q);
        A.Bend=std::atan2(Sine,Cosine)*57.29577951308232;
        A.Strain=Sine<1e-9?0:A.Bend/Sine*std::sqrt(P*P/(Fold*Fold)+Q*Q/(Lean*Lean));
        return A;
    }
    // The same for bare hands: a wrist asked for more than it can do turns the hand towards the forearm, softly, and only by the excess.
    inline FArm Solve(bool Right,const FAt& Rest,const FAt& Hand,const FAt& Along,const FAt& Palm)
    {
        FArm A=Hang(Right,Rest,Hand,Along.Unit(),Palm.Unit());
        // Turns the hand until Kept of its strain is left.
        const auto Give=[&](double Kept)
        {
            const FAt F=(A.Wrist-A.Elbow).Unit(),Axis=A.Along.Cross(F).Unit();
            const double T=A.Bend*(1-Kept/A.Strain)/57.29577951308232,C=std::cos(T),D=std::sin(T);
            const auto Turn=[&](const FAt& V){return V*C+Axis.Cross(V)*D+Axis*(Axis.Dot(V)*(1-C));};
            A.Along=Turn(A.Along);A.Palm=Turn(A.Palm);A.Bend*=Kept/A.Strain;A.Strain=Kept;
        };
        // The elbow follows the turned hand and takes a little of it back, so this closes in on the answer.
        for(int I=0;I<12&&A.Strain>.8;++I){Give(.8+.17*std::tanh((A.Strain-.8)/.17));A=Hang(Right,Rest,Hand,A.Along,A.Palm);}
        if(A.Strain>.97)Give(.97);
        return A;
    }
}
