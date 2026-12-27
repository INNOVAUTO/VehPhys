"""Generate deterministic, synthetic special-vehicle trajectories and error estimates."""
import json
from pathlib import Path
import torch
from vehphys.heavy import multi_axle, fleet, loader, articulated, integrate
from vehphys.terrain_ext import tracked,Tracks,test_road,crosswind,rut_step
from vehphys.soil import Soil

def t(q):
    return torch.tensor(q,dtype=torch.double)


def cases():
    for name,profile,v,grade,load,brake in [
            ('port','port',3.,0.,0.,.05),('mine','haul',6.,-.06,1.,.09),
            ('farm','ice',6.,0.,0.,.18),('earth','rock',1.,.02,0.,0.),
            ('moon','rock',1.,.02,0.,0.),('mars','rock',1.,.02,0.,0.),
            ('farm','thaw',5.,.01,0.,.01),('farm','paving',8.,.01,0.,.01)]:
        p=fleet(name,load)
        x=t([2. if profile=='rock' else 0.,0.,0.,v,0.,0.])
        n=2*len(p.layout.axles)
        u=x.new_zeros(n*2)
        u[:2]=.02 if profile!='ice' else 0.
        u[n:]=-brake*p.mass*p.gravity/n
        road=test_road(x,profile,slope=grade)
        opts=dict(vehicle=p,road=road,mu=1.)
        if profile=='paving':
            opts['wind']=crosswind(x,t([0.,10.]))
        yield name+'_'+profile,multi_axle,x,u,opts
        if profile=='rock':
            yield name+'_equalizer',multi_axle,x,u,dict(opts,equalizer=True)
    yield 'loader',loader,t([0.,0.,0.,.12]),t([2.,.12]),{}
    yield 'semitrailer',articulated,t([0,0,0,0,8,0,0,0]),t([.028,0,-2200,-3000,0]),{}
    for name,g in [('earth',9.81),('moon',1.62),('mars',3.71)]:
        yield name+'_tracks',tracked,t([0.,0.,0.,3.,0.,0.]),t([3.12,3.22]),dict(
            vehicle=Tracks(gravity=g),soil=Soil(),road=test_road(t(0.),'plane',slope=.03))


def run(fn,x,u,opts,steps):
    trace=[]
    for i in range(61):
        r=fn(x,u,**opts)
        if not r.valid:
            raise ValueError('initial or accepted state invalid')
        row=dict(t=i*.025,state=x.tolist())
        for k in ('fz','slope','residual','thrust','sinkage','slip_power','angle','rear_rate','rocker_angle','bogie_angle'):
            if k in r.aux:
                row[k]=r.aux[k].tolist()
        trace.append(row)
        if i==60:
            break
        out=integrate(fn,x,u,dt=.025,steps=steps,**opts)
        if not out.valid:
            return trace,'rejected'
        x=out.x
    return trace,'complete'


def repeat():
    road=test_road(t(0.),'plane')
    history=torch.zeros_like(road.height)
    passes=[]
    for trial in range(2):
        x=t([0,0,0,3,0,0])
        rows=[]
        for i in range(50):
            cmd=t([3.,3.])
            diag=tracked(x,cmd,road=road,history=history)
            rows.append([i*.02,float(x[0]),float(x[3]),float(diag.aux['resistance'].sum())])
            out,history=rut_step(x,cmd,road,history)
            assert out.valid
            x=out.x
        passes.append(rows)
    return passes


if __name__=='__main__':
    torch.set_num_threads(1)
    data={}
    for key,fn,x,u,opts in cases():
        steps=4 if key.endswith(('_rock','_equalizer')) else 1
        coarse,status=run(fn,x,u,opts,steps)
        trace,second=run(fn,x,u,opts,steps*2)
        n=min(len(coarse),len(trace))
        err=(t([z['state'] for z in trace[:n]])-t([z['state'] for z in coarse[:n]])).abs().amax(0)
        print(key,status,second,len(trace),float(err.max()),flush=True)
        data[key]=dict(command=u.tolist(),status=second,coarse_status=status,common=n,substeps=steps*2,
                       max_change=err.tolist(),trace=trace)
    Path('reports/field_runs.json').write_text(json.dumps(dict(cases=data,passes=repeat()),allow_nan=False))
