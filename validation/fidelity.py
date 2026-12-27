"""CommonRoad ST matched to D01. Compare only common observables across other models."""
from pathlib import Path
from time import perf_counter
import json
import math
import statistics
import numpy as np
import torch

from vehphys import Params, step
from validation.external import cr_parameters, cr_rhs, rk4


def matched(p):
    c=-p.tire.p_ky1*p.m*9.81/(p.a+p.b)
    return Params(a=p.a,b=p.b,m=p.m,iz=p.I_z,cf=c*p.b,cr=c*p.a)


def profile(speed,angle,dt=.01,n=100):
    p=cr_parameters(2)
    cfg=matched(p)
    state=np.array([0.,0.,angle,speed,0.,0.,0.])
    base=torch.zeros(2,dtype=torch.float64)
    action=base.new_tensor([angle,speed])
    rows=[]
    for i in range(n):
        state=rk4(lambda z:cr_rhs("st",z,[0.,0.],p),state,dt)
        d=step("D01",base,action,cfg,dt=dt,substeps=1)
        assert d.valid
        base=d.x
        rows.append([state[0],state[1],state[4],state[5],state[6]*speed,
                     float(base[1]),float(base[0])])
    a=np.array(rows)
    err=np.max(np.abs(a[:,3:5]-a[:,5:]),axis=0)
    assert np.isfinite(a).all() and max(err)<1e-9,err
    return a,err


def benchmark():
    p=cr_parameters(2)
    cfg=matched(p)
    cases=[(v,d) for v in (5.,15.,25.) for d in (-.04,.0,.04)]
    u=torch.tensor(cases,dtype=torch.float64)
    v,delta=u.T
    zero=torch.zeros_like(v)
    body=torch.stack([zero,zero,zero,v,zero,zero],-1)
    inputs={
        "K02":(body[:,:4],torch.stack([zero,delta],-1)),
        "D01":(body[:,4:],torch.stack([delta,v],-1)),
        "D03":(body,torch.stack([delta,zero,zero],-1)),
        "W01":(body,torch.stack([delta,delta,zero,zero,zero,zero,zero,zero],-1))}
    timed={}
    labels={}
    for name,(x0,cmd) in inputs.items():
        def run():
            x=x0
            trace=[]
            valid=[]
            limited=[]
            for i in range(100):
                result=step(name,x,cmd,cfg,dt=.01,substeps=1,mu=p.tire.p_dy1)
                valid.append(result.valid)
                limited.append(result.saturated)
                x=result.x
                if name=="K02":
                    r=v*torch.tan(delta)/(cfg.a+cfg.b)*torch.cos(torch.atan(cfg.b*torch.tan(delta)/(cfg.a+cfg.b)))
                else:
                    r=x[:,-1]
                trace.append(r)
            assert torch.stack(valid).all()
            return torch.stack(trace).T,torch.stack(limited).sum(0)
        run()
        times=[]
        for _ in range(3):
            start=perf_counter()
            rates,count=run()
            times.append(1000*(perf_counter()-start))
        timed[name]=dict(median_ms=statistics.median(times),raw_ms=times)
        labels[name]=dict(r=rates.tolist(),limited=count.tolist())
    refs=[]
    for i,(speed,angle) in enumerate(cases):
        data,err=profile(speed,angle)
        np.testing.assert_allclose(labels["D01"]["r"][i],data[:,3],rtol=0,atol=1e-9)
        refs.append(dict(speed=speed,angle=angle,reference=data[:,3].tolist(),errors=err.tolist()))
    for name,m in labels.items():
        for i in (0,3,6):
            np.testing.assert_allclose(m["r"][i],-np.array(m["r"][i+2]),atol=1e-12,rtol=0)
            assert max(map(abs,m["r"][i+1]))<1e-12
    return dict(cases=refs,models=labels,costs=timed,dt=.01,
                params={k:getattr(cfg,k) for k in ("a","b","m","iz","cf","cr","track")},
                mu=p.tire.p_dy1,torch=str(torch.__version__))


if __name__=="__main__":
    torch.set_num_threads(1)
    with torch.no_grad():
        result=benchmark()
    Path("reports/fidelity06.json").write_text(json.dumps(result,allow_nan=False),encoding="utf8")
    print("ST vs D01",np.max([r["errors"] for r in result["cases"]],axis=0))
    for model,run in result["models"].items():
        print(model,result["costs"][model]["median_ms"],[round(run["r"][i][-1],7) for i in (2,5,8)],run["limited"])
