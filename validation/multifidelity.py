"""Train on 1–4, choose a stiffness multiplier on 5, score 6–7 once."""
import json
from pathlib import Path
import numpy as np
import torch
from scipy.optimize import least_squares
from validation.measured import records, windows
from validation.benchmarks import compare
from vehphys.research import yaw_pair, combine_yaw


def features(z, grid):
    v = torch.from_numpy(z[:,:100,2])
    sw = torch.from_numpy(np.deg2rad(z[:,:100,1]))
    # Superposition provides separate gain and offset columns.
    x = v.new_zeros((len(grid),2,len(z),2))
    series = []
    for k in range(100):
        u = torch.stack((sw[:,k],torch.ones_like(sw[:,k])))
        x,kin = yaw_pair(x,u,v[:,k],grid[:,None,None])
        if k>=25:
            series.append(torch.cat((x[...,1],kin[None]),dim=0))
    return torch.stack(series,-1).flatten(2).transpose(1,2).numpy(), v[:,25:].flatten().numpy(), np.deg2rad(z[:,26:,3]).ravel()


def main():
    torch.set_num_threads(1)
    grid = torch.tensor([.5,.75,1.,1.25,1.5,2.],dtype=torch.double)
    data = []
    for i,split,frame in records():
        data.append(features(windows(frame),grid))
    a = np.concatenate([x[0] for x in data[:4]],axis=1)
    speed,y = [np.concatenate([x[k] for x in data[:4]]) for k in [1,2]]
    beta = np.array([np.linalg.lstsq(m,y,rcond=None)[0] for m in a])
    def predict(m):
        return np.einsum('ijk,ik->ij',m,beta)
    val = ((predict(data[4][0])-data[4][2])**2).mean(1)**.5
    best = int(val[:-1].argmin())
    print('validation',val,best,flush=True)
    dyn,kin = predict(a)[[best,-1]]
    def residual(w):
        return kin+(dyn-kin)/(1+np.exp(-w[0]-w[1]*(speed-15)/10))-y
    result = least_squares(residual,[2.,0.],bounds=(-8.,8.),max_nfev=40)
    assert result.success
    w = torch.from_numpy(result.x)
    report = dict(train=[1,2,3,4],selection=5,grid=grid.tolist(),validation=val.tolist(),
                  stiffness=grid[best].item(),gain_offset=beta.tolist(),gate=w.tolist(),tests=[])
    for i in [6,7]:
        m,v,target = data[i-1]
        pred = predict(m)
        blend = combine_yaw(*map(torch.from_numpy,[pred[best],pred[-1],v]),w).numpy()
        rmse = lambda y: float(np.mean((y-target)**2)**.5)
        values = dict(kinematic=rmse(pred[-1]), nominal=rmse(pred[2]), selected=rmse(pred[best]),blend=rmse(blend))
        comparisons = [compare('blend vs '+k,r,values['blend'],'rad/s') for k,r in values.items() if k!='blend']
        print(i,values,flush=True)
        report['tests'].append(dict(file=i,windows=len(v)//75,rmse=values,comparisons=comparisons))
    Path('reports/multifidelity.json').write_text(json.dumps(report,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
