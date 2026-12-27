"""Synchronous four-corner brake and road disturbance. No measured data."""
import math
import json
from pathlib import Path
import torch
from vehphys.actuators import Settings, initial, update
from vehphys.coupled import advance


def run(n):
    h=.001/n
    p=Settings(delay_steps=10*n)
    x=torch.tensor([0.,0.,0.,12.,0.,0.,37.5,37.5,37.5,37.5],dtype=torch.float64)
    z=x.new_zeros(14)
    f=x.new_zeros(4,2)
    state=initial(x[6:],p)
    energy=0.
    thermal=0.
    minimum=0.
    peak=0.
    rows=[]
    for i in range(600*n):
        t=i*h
        angle=.025*math.sin(math.pi*t/.6)**2
        command=x.new_tensor([angle,angle,0.,0.]+[0.]*4+[240. if i>=100*n else 0.]*4)
        road=x.new_zeros(4)
        if 200*n<i<320*n:
            road[0]=-.006*math.sin(math.pi*(t-.2)/.12)**2
        y=update(state,command,x[6:],h,p)
        o=advance(x,z,f,y.action,road,dt=h)
        energy=max(energy,float((y.battery-y.wheel-y.loss-y.heat).abs().max()))
        thermal=max(thermal,float((p.capacity*(y.state.temperature-state.temperature)+y.cooling-y.heat).abs().max()))
        minimum=min(minimum,float(o.dissipation.min()))
        peak=max(peak,float((o.force.norm(dim=-1)-.8*o.load).max()))
        if i%(5*n)==0:
            rows.append([t,*o.load.tolist(),*o.force[:,0].tolist(),*o.force[:,1].tolist(),
                         float(y.action[0]),float(y.action[4]),float(x[3]),float(state.temperature[0])])
        x,z,f,state=o.planar,o.ride,o.force,y.state
    assert all(math.isfinite(v) for row in rows for v in row)
    assert energy<1e-10 and thermal<1e-8 and minimum>=-1e-9 and peak<1e-8
    assert rows[21][14]==0 and rows[22][14]<0
    return dict(dt=h,rows=rows,final=x.tolist(),work_error=energy,thermal_error=thermal,
                minimum_dissipation=minimum,capacity_excess=peak)


if __name__=="__main__":
    runs=[run(n) for n in [1,2,4]]
    reference=runs[-1]
    errors=[abs(r["final"][3]-reference["final"][3]) for r in runs[:2]]
    assert errors[1]<errors[0] and errors[1]<.01,errors
    result=dict(fields="t FzFL FzFR FzRL FzRR FxFL FxFR FxRL FxRR FyFL FyFR FyRL FyRR deltaFL torqueFL vx tempFL",
                speed_error=errors,runs=runs)
    print(errors,reference["final"],reference["work_error"],reference["thermal_error"])
    Path("reports/stage03.json").write_text(json.dumps(result,allow_nan=False),encoding="utf8")
