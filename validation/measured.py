"""Additional real-record tests. Use no geographic data and no target feedback."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from vehphys import Params,step
from vehphys.calibration import revsted_command
from validation.real07 import windows,FIELDS,SPLIT
from validation.fetch07 import check


def records():
    manifest=json.loads(Path('reports/revsted07_verified.json').read_text())
    for i,split in enumerate(SPLIT,1):
        path=Path(f'.local_refs/revsted/Recording_{i}_ReVSTED.csv')
        entry=next(f for f in manifest if f['file']==path.name)
        if check(path,dict(entry,key=path.name))['sha256']!=entry['sha256']:
            raise ValueError('source digest changed')
        yield i,split,pd.read_csv(path,usecols=FIELDS)[FIELDS]


def brake_rows(frame):
    # Disjoint 0.50 s windows, only initial speed and applied controls for selection.
    z=frame.to_numpy()
    z=z[:len(z)//26*26].reshape(-1,26,5)
    mask=(np.abs(np.diff(z[:,:,0],axis=1)-.02)<1e-5).all(1)&np.isfinite(z).all((1,2))
    mask&=(z[:,0,2]>=5)&(z[:,0,2]<25)&(abs(z[:,:25,1])<60).all(1)
    mask&=(z[:,:25,4]>=1).all(1)
    return z[mask]


def stats(err):
    return dict(rmse=float(np.sqrt((err**2).mean())),bias=float(err.mean()),
                mae=float(abs(err).mean()),p95=float(np.quantile(abs(err),.95)))


def brake(z,k):
    state=torch.zeros((len(z),2),dtype=torch.double)
    state[:,1]=torch.from_numpy(z[:,0,2])
    action=state.new_zeros((len(z),3))
    for t in range(25):
        action[:,0]=-k*torch.from_numpy(z[:,t,4])
        result=step('L01',state,action,dt=.02,substeps=1)
        assert result.valid.all()
        state=result.x
    return state[:,1].numpy()-z[:,-1,2]


def yaw(frame):
    z=windows(frame)
    state=torch.zeros((len(z),2),dtype=torch.double)
    nonlinear=state.new_zeros((len(z),6))
    nonlinear[:,3]=torch.from_numpy(z[:,0,2])
    linear,pred,free=[],[],[]
    valid=torch.ones(len(z),dtype=torch.bool)
    for j in range(100):
        command=revsted_command(torch.from_numpy(np.deg2rad(z[:,j,1])),torch.from_numpy(z[:,j,2]))
        y=step('D01',state,command,dt=.02,substeps=1)
        assert y.valid.all()
        state=y.x
        action=torch.cat([command[:,:1],command.new_zeros((len(z),2))],1)
        f=step('D03',nonlinear,action,dt=.02,substeps=2,tire='fiala',mu=.9)
        valid=valid&f.valid
        nonlinear=f.x
        linear.append(state[:,1].numpy())
        free.append(nonlinear[:,-1].numpy())
    target=np.deg2rad(z[:,26:,3])
    lin=np.array(linear).T[:,25:]-target
    dyn=np.array(free).T[:,25:]-target
    use=valid.numpy()
    assert use.any()
    return dict(windows=len(z),failed=int((~use).sum()),D01=stats(lin),
        D03=stats(dyn[use]),D01_common=stats(lin[use]),zero_common=stats(target[use]),
        D03_speed=stats(nonlinear[use,3].numpy()-z[use,-1,2]))


def main():
    torch.set_num_threads(1)
    baseline=json.loads(Path('reports/real07.json').read_text())['trials']
    sample=[]
    results=[]
    for i,split,frame in records():
        b=brake_rows(frame)
        sample.append(b)
        row=dict(id=i,split=split,brake_windows=len(b))
        if split!='fit':
            row['yaw']=yaw(frame)
            assert abs(row['yaw']['D01']['rmse']-baseline[i-1]['rmse'])<1e-10
        results.append(row)
    train=np.concatenate(sample[:4])
    p=Params()
    # Fit force per raw unit from integrated longitudinal impulse, Euler drag quadrature.
    v=train[:,:25,2]
    force=(p.m*(train[:,0,2]-train[:,-1,2])/.5-p.drag*(v*abs(v)).mean(1)-p.m*p.g*p.rolling)
    pressure=train[:,:25,4].mean(1)
    gain=max(float(pressure@force/(pressure@pressure)),0.)
    for row,b in zip(results,sample):
        if len(b):
            row.update(braking=stats(brake(b,gain)),coast=stats(brake(b,0.)),
                       persistence=stats(b[:,0,2]-b[:,-1,2]))
        print(row['id'],len(b),row.get('braking',{}).get('rmse'),row.get('coast',{}).get('rmse'),
              row.get('yaw',{}).get('D03',{}).get('rmse'),flush=True)
    print('effective gain',gain)
    Path('reports/measured.json').write_text(json.dumps(dict(force_per_signal=gain,records=results),
        allow_nan=False,indent=2))


if __name__=='__main__':
    main()
