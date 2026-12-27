"""Training-file sensitivity and paired error summaries. No holdout refit."""
import json
from pathlib import Path
import numpy as np
import torch
from validation.measured import records, windows, brake_rows, brake
from validation.real07 import basis
from vehphys import Params


def fit(samples, omit):
    parts=[r for i,r in enumerate(samples) if i!=omit]
    A,B,P,F=map(sum,zip(*parts))
    return np.linalg.solve(A,B),float(max(0.,F/P))


def compare(err,ref):
    d=np.mean(np.abs(err)-np.abs(ref),axis=1)
    return dict(windows=len(d),fraction_improved=float((d<0).mean()),
                median_paired_mae_difference=float(np.median(d)),
                rmse=float(np.mean(err**2)**.5))


def main():
    torch.set_num_threads(1)
    p=Params()
    samples=[]
    output=[]
    for i,split,frame in records():
        b=brake_rows(frame)
        z=windows(frame)
        X=basis(z)[:,25:,:]
        y=np.deg2rad(z[:,26:,3])
        if split=='fit':
            v=b[:,:25,2]
            coeff=b[:,:25,4].mean(1)
            target=p.m*(b[:,0,2]-b[:,-1,2])/.5-p.drag*(v*abs(v)).mean(1)-p.m*p.g*p.rolling
            D=X.reshape(-1,2)
            samples.append((D.T@D,D.T@y.ravel(),coeff@coeff,coeff@target))
            continue
        if split=='validation':
            continue
        for omit in [-1,0,1,2,3]:
            gain,k=fit(samples,omit)
            row=dict(held_out=i,omitted=omit+1 if omit>=0 else None,gain=gain.tolist(),brake_gain=k,
                     yaw=compare(X@gain-y,X[...,0]/16-y))
            if len(b):
                row['brake']=compare(brake(b,k)[:,None],brake(b,0.)[:,None])
            output.append(row)
    for r in output:
        print(r['held_out'],r['omitted'],r['gain'][0],r['brake_gain'],r['yaw']['rmse'],r.get('brake',{}).get('rmse'))
    Path('reports/influence.json').write_text(json.dumps(output,allow_nan=False,indent=2))


if __name__=='__main__':
    main()
