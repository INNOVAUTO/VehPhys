"""Compare two learned regressions on matched synthetic braking transitions."""
import json
import random
from pathlib import Path
import torch
from vehphys.world import Snapshot, advance
from vehphys.brake_world import features, brakes, rollout
from validation.benchmarks import compare


def sample(state,a):
    slope = .10+random.Random((state.seed<<32)+state.tick).uniform(-.002,.002)
    new = advance(state,a)
    return [state.speed,state.temperature,a,slope,new.speed,new.temperature],new


def fit():
    rng = random.Random(871)
    rows = [sample(Snapshot(speed=rng.uniform(6,22),temperature=rng.uniform(25,540),seed=i),
                   rng.uniform(0,1))[0] for i in range(8000)]
    z = torch.tensor(rows,dtype=torch.double)
    x,a,g = z[:,:2],z[:,2],z[:,3]
    phi = features(x,a,g)
    delta = z[:,4:]-x
    # Infer force from training transitions. No teacher's internal force label.
    force = brakes(x[:,0],a,g)/60000-2*delta[:,0]
    coef = torch.linalg.solve(phi.T@phi+1e-5*torch.eye(phi.shape[1],dtype=x.dtype),
                              phi.T@torch.column_stack((force,delta)))
    return coef[:,0],coef[:,1:]


def main():
    torch.set_num_threads(1)
    fw,dw = fit()
    paths=[]
    for seed in range(9100,9112):
        for share in (.0,.4,.8):
            state=Snapshot(seed=seed,speed=8.+seed%7,temperature=240.+(seed%5)*28)
            path=[]
            for k in range(80):
                row,state=sample(state,.25 if k<20 else share)
                path.append(row)
            paths.append(path)
    z = torch.tensor(paths,dtype=torch.double).transpose(0,1)
    x,a,g,target = z[0,:,:2],z[:,:,2],z[:,:,3],z[:,:,4:]
    assert target[...,0].max()<25 and target[...,1].max()<600
    def run(actions):
        return rollout(x,actions,g,fw)
    learned = run(a)
    free = rollout(x,a,g,dw,False)
    assert torch.equal(learned[:20,0::3],learned[:20,1::3])
    def rmse(p):
        return (p-target).square().mean((0,1)).sqrt()
    def impact(p):
        return p[-1,2::3]-p[-1,::3]
    def effect(p):
        return (impact(p)-impact(target)).square().mean(0).sqrt()
    def closure(p):
        prev=torch.cat((x[None],p[:-1]))
        f=brakes(prev[...,0],a,g)-120000*(p[...,0]-prev[...,0])
        work=f*.25*(prev[...,0]+p[...,0])
        return (180000*(p[...,1]-prev[...,1])+125*(p[...,1]-25)-work).abs().max().item()
    rows=[]
    for name,metric in [('40 s path',rmse),('retarder effect at 40 s',effect)]:
        for i,unit in enumerate(('m/s','degC')):
            rows.append(compare(name,float(metric(free)[i]),float(metric(learned)[i]),unit))
    scale=a.new_tensor(1.,requires_grad=True)
    def objective(s):
        return run(a*s)[-1,:,1].mean()
    grad=torch.autograd.grad(objective(scale),scale)[0].item()
    fd=float((objective(1.000001)-objective(.999999))/2e-6)
    assert abs(grad-fd)<1e-5 and closure(learned)<1e-5
    result=dict(training_samples=8000,test_seeds=list(range(9100,9112)),branches=36,steps=80,
                constrained_weights=fw.tolist(),direct_weights=dw.tolist(),comparisons=rows,
                max_heat_defect_J=[closure(free),closure(learned)],gradient=grad,central_difference=fd,
                trace={k:p[:,:3].tolist() for k,p in [('teacher',target),('direct',free),('constrained',learned)]})
    Path('reports/thermal_world.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    for row in rows:
        print(row)


if __name__=='__main__':
    main()
