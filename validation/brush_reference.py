"""Parabolic normal pressure brush quadrature in a dimensionless contact patch."""
import json
import math
from pathlib import Path


def integrate(demand, cap, n):
    # s=0 at leading edge. Stick density 2*s*demand, Coulomb density 6*s*(1-s)*cap.
    return math.fsum(min(2*s*demand,6*s*(1-s)*cap)
                     for s in ((i+.5)/n for i in range(n))) / n


def formula(demand, cap):
    if cap == 0:
        return 0.
    t = min(demand/(3*cap),1.)
    return cap*t*(3-3*t+t*t)


def run():
    rows=[]
    for fz in (0.,1000.,4000.,8000.):
        cap = .8*fz
        for slip in (-.3,-.02,0.,.02,.3):
            for angle in (-.25,-.03,0.,.03,.25):
                x,y = 100000*slip,-40000*math.tan(angle)
                d = math.hypot(x,y)
                target = formula(d,cap)
                observed = integrate(d,cap,4096)
                assert abs(observed-target)<.001
                assert 0<=target<=cap+1e-10
                scale = target/d if d else 1.
                fx,fy = x*scale,y*scale
                assert -fx*slip+fy*math.tan(angle)<=0
                rows.append([fz,slip,angle,fx,fy,observed-target])
    obj = dict(columns=["Fz_N","kappa","alpha_rad","Fx_N","Fy_N","quadrature_minus_formula_N"],
               grid=rows,mu=.8,quadrature_points=4096)
    Path("reports/brush_reference.json").write_text(json.dumps(obj,indent=2))
    print(len(rows),max(abs(row[-1]) for row in rows))


if __name__=="__main__":
    run()
