"""Conditional yaw replay on held-out ReV-StED recordings. No location export."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import torch
from vehphys import step, Params

FIELDS = ['INS_time_sec','SW_pos_obd','INS_velCOG_hor_x','rate_hor_z','brake_pressure_obd']
SPLIT = ['fit']*4+['validation','test','test']


def windows(frame):
    a=frame[FIELDS].to_numpy(dtype=float)
    clipped=a[:len(a)//101*101].reshape(-1,101,5)
    valid=np.isfinite(clipped).all((1,2))
    valid &= (abs(np.diff(clipped[:,:,0],axis=1)-.02)<1e-5).all(1)
    valid &= ((clipped[:,:,2]>=5)&(clipped[:,:,2]<25)&(abs(clipped[:,:,1])<=90)).all(1)
    return clipped[valid]


def basis(rows):
    x=torch.zeros((2,len(rows),2),dtype=torch.float64)
    data=torch.from_numpy(rows)
    series=[]
    for j in range(100):
        sw=data[:,j,1].deg2rad()
        delta=.05*torch.stack([sw,torch.ones_like(sw)])
        u=torch.stack([delta,data[:,j,2].expand_as(delta)],-1)
        out=step('D01',x,u,dt=.02,substeps=1)
        if not out.valid.all():
            raise ValueError('domain')
        x=out.x
        series.append(x[:,:,1].T.numpy()/.05)
    return np.stack(series,axis=1)


def main():
    torch.set_num_threads(1)
    verified={f['file']:f for f in json.loads(Path('reports/revsted07_verified.json').read_text())}
    audit=[]
    trials=[]
    for i,split in enumerate(SPLIT,1):
        f=Path(f'.local_refs/revsted/Recording_{i}_ReVSTED.csv')
        if hashlib.sha256(f.read_bytes()).hexdigest()!=verified[f.name]['sha256']:
            raise ValueError('wrong file')
        df=pd.read_csv(f,usecols=FIELDS)
        t=df.INS_time_sec.to_numpy()
        if not (np.diff(t)>0).all():
            raise ValueError('time order')
        rows=windows(df)
        audit.append(dict(id=i,split=split,rows=len(df),gaps=int((np.diff(t)>.02001).sum()),windows=len(rows)))
        trials.append((basis(rows)[:,25:],np.deg2rad(rows[:,26:,3]),rows[:,26:,2],rows[:,26:,4]))
    X=np.concatenate([r[0] for r in trials[:4]])
    y=np.concatenate([r[1] for r in trials[:4]])
    gram=X.transpose(0,2,1)@X
    xy=(X.transpose(0,2,1)@y[...,None])[...,0]
    def fit(index):
        return np.linalg.solve(gram[index].sum(0),xy[index].sum(0))
    coef=fit(slice(None))
    rng=np.random.default_rng(42)
    boot=[fit(rng.integers(len(X),size=len(X))) for _ in range(400)]
    def metrics(err):
        return dict(n=int(err.size),rmse=float(np.sqrt(np.mean(err**2))),mae=float(np.mean(abs(err))),
                    p95=float(np.quantile(abs(err),.95)),bias=float(err.mean()))
    for row,(x,target,v,b) in zip(audit,trials):
        err=x@coef-target
        row.update(metrics(err),zero=metrics(target)['rmse'],
                   nominal=metrics(x[...,0]/16-target)['rmse'])
        row['bins']={k:metrics(err[mask]) for k,mask in {
            '5-10':v<10,'10-15':(v>=10)&(v<15),'15-25':v>=15,'brake_signal':b>1}.items() if mask.any()}
        print(row['id'],row['windows'],row['gaps'],row['rmse'],row['nominal'],row['zero'])
    report=dict(trials=audit,params=vars(Params()),gain_offset=coef.tolist(),
                ci95=np.quantile(boot,[.025,.975],axis=0).tolist(),
                design_condition=float(np.linalg.cond(X.reshape(-1,2))))
    print(coef,report['ci95'])
    Path('reports/real07.json').write_text(json.dumps(report,allow_nan=False,indent=2))


if __name__=='__main__':
    main()
