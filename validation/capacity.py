"""Infer the active capacity branch. Test the simulator and parameter shifts."""
import json,random
from pathlib import Path
import torch
from validation.thermal_world import sample
from vehphys.world import Snapshot
from vehphys.brake_world import brakes,rollout
from vehphys.identified import capacity_step
from validation.benchmarks import compare


def identify():
    rng=random.Random(871)
    rows=[sample(Snapshot(speed=rng.uniform(6,22),temperature=rng.uniform(25,540),seed=i),
                 rng.uniform(0,1))[0] for i in range(8000)]
    z=torch.tensor(rows,dtype=torch.double)
    v,t,a,g,v1,_=z.T
    limited=(v1-v)>1e-7
    force=brakes(v,a,g)-120000*(v1-v)
    design=torch.stack([torch.ones_like(t),t-400],-1)
    coeff=torch.linalg.lstsq(design[limited],force[limited]).solution
    assert coeff[1]<0
    return coeff,int(limited.sum()),t[limited].min().item(),t[limited].max().item()


def paths():
    series=[]
    for seed in range(9100,9112):
        for share in (.0,.4,.8):
            state=Snapshot(seed=seed,speed=8.+seed%7,temperature=240.+(seed%5)*28)
            rows=[]
            for k in range(80):
                row,state=sample(state,.25 if k<20 else share)
                rows.append(row)
            series.append(rows)
    return torch.tensor(series,dtype=torch.double).transpose(0,1)


def main():
    torch.set_num_threads(1)
    coeff,n,t0,t1=identify()
    z=paths()
    start,a,g,truth=z[0,:,:2],z[:,:,2],z[:,:,3],z[:,:,4:]
    old=json.loads(Path('reports/thermal_world.json').read_text())
    w=z.new_tensor(old['constrained_weights'])
    nominal=rollout(start,a,g,w)
    def run(actions,b):
        x=start
        seq=[]
        for share,slope in zip(actions,g):
            x=capacity_step(x,share,slope,b)
            seq.append(x)
        return torch.stack(seq)
    proposed=run(a,coeff)
    assert torch.equal(proposed[:20,0::3],proposed[:20,2::3])
    rows=[]
    for delta in (0,-20,20):
        # Perturb the true fade onset without changing the fitted model.
        ref=truth if delta==0 else run(a,z.new_tensor([45500+195*delta,-195]))
        assert ref[...,0].max()<25 and ref[...,1].max()<600
        for metric in ('path','intervention'):
            def error(x):
                e=x-ref
                if metric=='intervention':
                    e=e[-1,2::3]-e[-1,::3]
                return e.reshape(-1,2).square().mean(0).sqrt()
            for i,unit in enumerate(('m/s','degC')):
                rows.append(compare(f'{metric}, onset shift {delta} C',float(error(nominal)[i]),
                                    float(error(proposed)[i]),unit))
    s=z.new_tensor(1.,requires_grad=True)
    def objective(v):
        return run(v*a,coeff)[-1,:,1].mean()
    derivative=torch.autograd.grad(objective(s),s)[0].item()
    fd=float((objective(1.000001)-objective(.999999))/2e-6)
    assert abs(derivative-fd)<1e-5
    result=dict(coefficients=coeff.tolist(),active_samples=n,active_temperature=[t0,t1],
                gradient=derivative,central_difference=fd,comparisons=rows)
    Path('reports/capacity.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    print(coeff,n,derivative,fd)
    print([round(r['reduction_percent'],3) for r in rows])


if __name__=='__main__':
    main()
