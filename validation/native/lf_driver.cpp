// Drivers receive body-frame forces, not throttle or steering commands.
// Original LFDM headers and extracted upstream definitions precede this file.
#include <cstdio>

int main(int argc, char**) {
    // Input replay, columns psi u v r, then four body Fx and four body Fy.
    if (argc>1) {
        double h,u,v,r;
        std::vector<double> x(4),y(4);
        while(std::scanf("%lf%lf%lf%lf",&h,&u,&v,&r)==4) {
            for(auto& z:x) if(std::scanf("%lf",&z)!=1) return 2;
            for(auto& z:y) if(std::scanf("%lf",&z)!=1) return 2;
            d18::VehicleState q;
            d18::VehicleParam p;
            p._m=1500.; p._a=1.2; p._b=1.6; p._jz=2500.;
            p._muf=p._mur=p._hrcf=p._hrcr=p._jxz=0.;
            p._cf=p._cr=1.6;
            q._psi=h; q._u=u; q._v=v; q._wz=r;
            d18::computeVehRHS(q,p,x,y);
            std::printf("%.17g %.17g %.17g %.17g %.17g\n",
                        q._dx,q._dy,q._udot,q._vdot,q._wzdot);
        }
        return 0;
    }
    // Axle representation, four-corner representation, and pure differential brake.
    for (int n = -10; n <= 10; ++n) {
        const double t = n / 10.;
        d11::VehicleState s;
        d11::VehicleParam p;
        p._a=1.2; p._b=1.6; p._m=1340.; p._muf=40.; p._mur=40.; p._jz=2500.;
        s._psi=.3*t; s._u=12.; s._v=.2*t; s._wz=.07*t;
        std::vector<double> x={200.*t,-100.*t}, y={1300.*t,-400.*t};
        d11::computeVehRHS(s,p,x,y);
        d18::VehicleState v;
        d18::VehicleParam q;
        q._a=1.2; q._b=1.6; q._m=1500.; q._muf=0.; q._mur=0.; q._jz=2500.;
        q._hrcf=q._hrcr=q._jxz=0.; q._cf=q._cr=1.6;
        v._psi=.3*t; v._u=12.; v._v=.2*t; v._wz=.07*t;
        std::vector<double> X={100.*t,100.*t,-50.*t,-50.*t}, Y={650.*t,650.*t,-200.*t,-200.*t};
        d18::computeVehRHS(v,q,X,Y);
        std::printf("body %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n",
            t,s._dx,s._dy,s._udot,s._vdot,s._wzdot,v._dx,v._dy,v._udot,v._vdot,v._wzdot,v._wxdot);
        X[0]-=100.*t; X[1]+=100.*t;
        d18::computeVehRHS(v,q,X,Y);
        std::printf("split %.17g %.17g\n", t,v._wzdot);
    }
    d24::VehicleParam p;
    p._a=1.2; p._b=1.6; p._m=1340.; p._muf=p._mur=40.;
    d24::VehicleState state;
    d24::TMeasyParam tire;
    d24::SuspensionParam spring;
    d24::TMeasyState a,b,c,d;
    d24::SuspensionState i,j,k,l;
    d24::initializeTireSus(state,a,b,c,d,i,j,k,l,p,tire,spring);
    std::printf("static %.17g %.17g %.17g %.17g %.17g %.17g\n",
                a._fz,b._fz,c._fz,d._fz,a._xt*tire._kt,i._xs*spring._ks);
    for (int n=0; n<=60; ++n) {
        double f=0., g=0., s=n*.01;
        d11::tmxy_combined(f,g,s,100000.,.1,4000.,.4,3000.);
        std::printf("tire %.17g %.17g %.17g\n",s,f,g);
    }
}
