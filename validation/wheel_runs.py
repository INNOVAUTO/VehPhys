"""Short torque-driven trials on heterogeneous fields. No field calibration."""
import json
from pathlib import Path
import torch
from vehphys.heavy import integrate, fleet
from vehphys.wheels import WheelGroup, rolling
from vehphys.terrain_ext import test_road


def trial(name, surface, speed, radius, inertia, stiffness, slope, bank, amplitude):
    p = fleet(name, .6 if name=='mine' else 0.)
    n = 2*len(p.layout.axles)
    w = WheelGroup(radius,inertia,stiffness)
    x = torch.tensor([2.137,.131,.03,speed,.01,0]+[speed/radius]*n,dtype=torch.double)
    road = test_road(x,surface,slope=slope,bank=bank,amplitude=amplitude)
    torque = -p.mass*p.gravity*radius*.035/n
    def simulate(scale,steps):
        z = x
        cmd = x.new_tensor([.012,.012]+[0.]*(n-2)+[torque]*n)
        u = torch.cat((cmd[:n],cmd[n:]*scale))
        for _ in range(4):
            out = integrate(rolling,z,u,dt=.04,steps=steps,vehicle=p,wheel=w,road=road,
                            equalizer=name in ('moon','mars'))
            if not out.valid:
                raise ValueError(f'{name} invalid at step {_}')
            z = out.x
        return z
    scale = x.new_tensor(1.,requires_grad=True)
    result = simulate(scale,4)
    derivative = torch.autograd.grad(result[3],scale)[0].item()
    h = 1e-4
    numerical = float((simulate(1+h,4)[3]-simulate(1-h,4)[3])/(2*h))
    fine = simulate(1.,8)
    assert abs(numerical-derivative)<1e-7 and derivative<0
    return dict(vehicle=name,surface=surface,initial_mps=speed,final_mps=float(result[3].detach()),
                grade=slope,bank=bank,amplitude=amplitude,radius_m=radius,inertia_kg_m2=inertia,
                stiffness_N=stiffness,torque_Nm=torque,autograd=derivative,central_difference=numerical,
                step_halving_mps=float(abs(result[3].detach()-fine[3])))


if __name__=='__main__':
    torch.set_num_threads(1)
    rows=[]
    for config in [('port','port',6,.45,65,45000,.015,.01,.8),
                   ('mine','haul',9,1.8,14000,650000,-.06,.02,.6),
                   ('farm','thaw',4,.65,60,18000,.03,-.01,.6),
                   ('farm','ice',6,.65,60,18000,0,.005,1),
                   ('moon','rock',1,.26,4,500,.02,0,.6),
                   ('mars','rock',1.5,.26,4,500,.03,.02,.8)]:
        rows.append(trial(*config))
        print(rows[-1],flush=True)
    Path('reports/wheel_runs.json').write_text(json.dumps(rows,indent=2,allow_nan=False))
