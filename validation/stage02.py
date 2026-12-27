"""Analytical handling and modal checks, mirrored open-loop S steer."""
import json
import math
from pathlib import Path

import torch
from vehphys import Params, rhs, step


def steady():
    p = Params()
    L = p.a+p.b
    results = []
    for speed in (5.,15.,25.):
        delta = .02
        r = speed*delta/(L+p.m*speed**2*(p.b/p.cf-p.a/p.cr)/L)
        vy = r*(p.b-p.m*p.a*speed**2/(L*p.cr))
        x = torch.tensor([vy,r],dtype=torch.float64)
        u = x.new_tensor([delta,speed])
        assert rhs("D01",x,u).dx.abs().max() < 1e-12
        results.append([speed,vy,r,speed/r])
    return results


def modes():
    p = Params(a=1.4,b=1.4,cs=0.)
    freq = {}
    for name, n in [("V01",2),("V04",7)]:
        x = torch.zeros(n*2,dtype=torch.float64)
        u = x.new_zeros(2 if name=="V01" else 4)
        A = torch.autograd.functional.jacobian(lambda z:rhs(name,z,u,p).dx,x)
        eig = torch.linalg.eigvals(A)
        assert eig.real.abs().max() < 1e-8
        freq[name] = sorted(float(e.imag)/(2*math.pi) for e in eig if e.imag>0)
        assert len(freq[name]) == n
    b = p.ks/p.ms+(p.ks+p.kt)/p.mu_mass
    disc = math.sqrt(b*b-4*p.ks*p.kt/(p.ms*p.mu_mass))
    expected = [math.sqrt((b+s*disc)/2)/(2*math.pi) for s in (-1,1)]
    for value in expected:
        for values in freq.values():
            assert min(abs(value-v) for v in values)<1e-9
    freq["analytic"] = expected
    return freq


def sweep(name, sub):
    x = torch.tensor([[0.,0.,0.,15.,0.,0.]]*2,dtype=torch.float64)
    rows = [x]
    for i in range(200):
        angle = .032*math.sin(2*math.pi*(i+.5)/150) if i<150 else 0.
        u = x.new_zeros((2,3 if name=="D03" else 8))
        u[:,0] = x.new_tensor([angle,-angle])
        if name=="W01":
            u[:,1] = u[:,0]
        y = step(name,x,u,dt=.02,substeps=sub,mu=.8,tire="fiala")
        assert y.valid.all()
        x = y.x
        rows.append(x)
    track = torch.stack(rows)
    torch.testing.assert_close(track[:,0],track[:,1]*x.new_tensor([1,-1,-1,1,-1,-1]),
                               rtol=1e-10,atol=1e-10)
    return track[:,0]


def experiment():
    report = dict(steady=steady(),modes=modes(),dt=.02,runs={})
    for name in ("D03","W01"):
        tracks = [sweep(name,n) for n in (1,2,4)]
        error = [(t-tracks[-1]).abs().amax(0).tolist() for t in tracks[:2]]
        assert max(error[1]) < max(error[0]) and max(error[1]) < 1e-5
        report["runs"][name] = dict(error=error, states=tracks[-1].tolist())
        print(name,error,tracks[-1][-1])
    print(report["modes"],report["steady"])
    Path("reports/stage02.json").write_text(json.dumps(report,allow_nan=False),encoding="utf8")


if __name__ == "__main__":
    experiment()
