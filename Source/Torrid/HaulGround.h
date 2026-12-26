#pragma once
#include <cmath>
#include <vector>

/**
 * The street along the ice porter's haul as it is drawn: a grid of heights that her feet and the cart's wheels stand on.
 * Plain numbers, no engine types, so Tools/test_haul.py runs the same code on its own.
 *
 * Metres, in the pitch's frame (Porter.inl): X along her haul, Y across it, heights above the pitch centre's.
 */
struct FHaulGround
{
    static constexpr double CellX=.02,CellY=.04;
    double X0=0,Y0=0;
    int Nx=0,Ny=0;
    std::vector<float> Z,Drawn,Made;
    std::vector<double> Even;
    std::size_t Seen=0;
    int Row=0;

    void Lay(double Xa,double Xb,double Ya,double Yb)
    {
        X0=Xa;Y0=Ya;Nx=int((Xb-Xa)/CellX)+1;Ny=int((Yb-Ya)/CellY)+1;
        Z.clear();Row=0;Drawn.assign(std::size_t(Nx)*Ny,-1.e9f);
    }
    // Marks and inlays are drawn a finger proud of what they lie on, so that they don't flicker. A wheel does not feel that:
    // Above is a point's height over the bare road's grade, and this what it is to stand on.
    static double Felt(double Above)
    {
        if(Above>=.139)return .14+(Above-.14)*.25;
        if(Above<=0.)return Above;
        return Above<.028?Above*.25:Above<.051?.007+(Above-.028)*(.044/.023):Above;
    }
    // One drawn triangle, corners X, Y, Z. The highest one over a cell counts. Returns how many cells it had to look at.
    int Add(const double (&A)[3],const double (&B)[3],const double (&C)[3])
    {
        const double D=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);
        if(std::fabs(D)<1.e-9)return 0;
        const int Ia=Clamp(std::ceil((Least(A[0],B[0],C[0])-X0)/CellX),0,Nx),Ib=Clamp(std::floor((Most(A[0],B[0],C[0])-X0)/CellX),-1,Nx-1);
        const int Ja=Clamp(std::ceil((Least(A[1],B[1],C[1])-Y0)/CellY),0,Ny),Jb=Clamp(std::floor((Most(A[1],B[1],C[1])-Y0)/CellY),-1,Ny-1);
        for(int J=Ja;J<=Jb;++J)for(int I=Ia;I<=Ib;++I)
        {
            const double X=X0+I*CellX-A[0],Y=Y0+J*CellY-A[1];
            const double U=(X*(C[1]-A[1])-Y*(C[0]-A[0]))/D,V=((B[0]-A[0])*Y-(B[1]-A[1])*X)/D;
            if(U<-1.e-6 || V<-1.e-6 || U+V>1.+1.e-6)continue;
            float& At_=Drawn[std::size_t(J)*Nx+I];
            At_=std::fmax(At_,float(A[2]+U*(B[2]-A[2])+V*(C[2]-A[2])));
        }
        return Ib<Ia || Jb<Ja?0:(Ib-Ia+1)*(Jb-Ja+1);
    }
    // Grade(X,Y) is the bare road's height, asked for every EvenX by EvenY cells: it bends by less than .1 mm between them.
    // Floor(X,Y) is what the game takes the floor to be, asked only where nothing is drawn. Some does the next Rows rows and
    // says whether that was the last; Finish does them all and returns the share of the cells something is drawn over.
    static constexpr int EvenX=16,EvenY=8;
    template<class T,class S> bool Some(const T& Grade,const S& Floor,int Rows)
    {
        const int Mx=Nx/EvenX+2,My=Ny/EvenY+2;
        if(!Row)
        {
            Even.resize(std::size_t(Mx)*My);Made.resize(Drawn.size());Seen=0;
            for(int J=0;J<My;++J)for(int I=0;I<Mx;++I)Even[std::size_t(J)*Mx+I]=Grade(X0+I*EvenX*CellX,Y0+J*EvenY*CellY);
        }
        for(;Rows>0 && Row<Ny;--Rows,++Row)for(int I=0;I<Nx;++I)
        {
            const std::size_t N=std::size_t(Row)*Nx+I;
            if(Drawn[N]<-1.e8f){Made[N]=float(Floor(X0+I*CellX,Y0+Row*CellY));continue;}
            const double* A=&Even[std::size_t(Row/EvenY)*Mx+I/EvenX];const double* B=A+Mx;
            const double Fx=double(I%EvenX)/EvenX,Fy=double(Row%EvenY)/EvenY;
            const double G=(A[0]*(1.-Fx)+A[1]*Fx)*(1.-Fy)+(B[0]*(1.-Fx)+B[1]*Fx)*Fy;
            Made[N]=float(G+Felt(Drawn[N]-G));++Seen;
        }
        if(Row<Ny)return false;
        Z.swap(Made);
        Drawn.clear();Drawn.shrink_to_fit();Made.clear();Made.shrink_to_fit();Even.clear();
        return true;
    }
    template<class T,class S> double Finish(const T& Grade,const S& Floor){Some(Grade,Floor,Ny);return Share();}
    double Share()const{return Z.empty()?0.:double(Seen)/double(Z.size());}
    bool Ready()const{return !Z.empty();}
    bool Covers(double X,double Y)const{return Ready() && X>=X0 && Y>=Y0 && X<=X0+(Nx-1)*CellX && Y<=Y0+(Ny-1)*CellY;}
    double At(double X,double Y)const
    {
        if(!Ready())return 0.;
        const double U=std::fmin(std::fmax((X-X0)/CellX,0.),Nx-1.001),V=std::fmin(std::fmax((Y-Y0)/CellY,0.),Ny-1.001);
        const int I=int(U),J=int(V);
        const float* A=&Z[std::size_t(J)*Nx+I];const float* B=A+Nx;
        const double Fx=U-I,Fy=V-J;
        return (A[0]*(1.-Fx)+A[1]*Fx)*(1.-Fy)+(B[0]*(1.-Fx)+B[1]*Fx)*Fy;
    }
    // How high a wheel of radius R stands with its hub over X, Y, rolling along Fx, Fy: the height of its lowest point if the
    // street under it were flat. It rides up a kerb as the edge meets its rim, before its hub is there.
    double Under(double X,double Y,double Fx,double Fy,double R)const
    {
        double Best=-1.e9;
        const int N=int(R*.9/CellX);
        for(int I=-N;I<=N;++I)
        {
            const double D=I*CellX;
            Best=std::fmax(Best,At(X+Fx*D,Y+Fy*D)+std::sqrt(R*R-D*D)-R);
        }
        return Best;
    }
private:
    static double Least(double A,double B,double C){return std::fmin(A,std::fmin(B,C));}
    static double Most(double A,double B,double C){return std::fmax(A,std::fmax(B,C));}
    static int Clamp(double V,int Lo,int Hi){return V<Lo?Lo:V>Hi?Hi:int(V);}
};
