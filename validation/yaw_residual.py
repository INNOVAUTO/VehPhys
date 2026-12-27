"""Retrospective speed-scheduled yaw residuals. No target history as input."""
import json
from pathlib import Path
import torch
import numpy as np
from validation.measured import records,windows
from validation.benchmarks import compare
from vehphys.research import yaw_pair


def signature(sw,v):
    p=(v-15)/10
    # Two causal first-order filters. Initialize at the first steering sample.
    slow,fast=sw[:,0],sw[:,0]
    cols=[]
    for j in range(100):
        u=sw[:,j]-.19
        slow=.88*slow+.12*sw[:,j]
        fast=.55*fast+.45*sw[:,j]
        h=fast-slow
        cols.append(torch.stack((u,torch.ones_like(u),p[:,j]*u,p[:,j],h,p[:,j]*h,
                                 u.abs()*u,u.square(),p[:,j]**2*u,p[:,j]**2,
                                 sw[:,j]-fast,torch.tanh(6*h)),0))
    return torch.stack(cols,-1)


def features(sw,v):
    steer=signature(sw,v)
    x=v.new_zeros(steer.shape[0],len(v),2)
    result=[]
    for k in range(100):
        x,kin=yaw_pair(x,steer[:,:,k],v[:,k])
        if k>=25:
            result.append(torch.cat((x[...,1],kin)))
    return torch.stack(result,-1).flatten(1).T


NAMES={'constant':[0,1], 'speed':[0,1,2,3], 'transient':[0,1,2,3,4,5],
       'nonlinear':list(range(10)), 'memory':list(range(12)),
       'joint':[0,1,2,3,4,5,6,7,12,13,16,17],
       'joint_full':list(range(24))}


def main():
    torch.set_num_threads(1)
    data=[]
    for i,_,frame in records():
        z=windows(frame)
        m=features(torch.from_numpy(np.deg2rad(z[:,:100,1])),torch.from_numpy(z[:,:100,2]))
        data.append((m.numpy(), np.deg2rad(z[:,26:,3]).ravel()))
        print('file',i,len(z),flush=True)
    a,y=map(np.concatenate,zip(*data[:4]))
    def fit(cols,reg):
        x=a[:,cols]
        scale=np.sqrt(np.mean(x*x,axis=0))
        x=x/scale
        w=np.linalg.solve(x.T@x+reg*len(y)*np.eye(len(cols)),x.T@y)/scale
        beta=np.zeros(24)
        beta[cols]=w
        return beta
    def error(b,d):
        return float(np.mean((d[0]@b-d[1])**2)**.5)
    fitted={}
    for name,cols in NAMES.items():
        choices=[(fit(cols,l),l) for l in ([0.] if name=='constant' else [1e-7,1e-5,.001,.01])]
        b,l=min(choices,key=lambda p:error(p[0],data[4]))
        fitted[name]=dict(beta=b.tolist(),ridge=l,validation=error(b,data[4]))
    best=min((k for k in fitted if k!='constant'),key=lambda k:fitted[k]['validation'])
    ref=json.loads(Path('reports/multifidelity.json').read_text())
    tests=[]
    for i,d in enumerate(data[5:],6):
        m,t=d
        errors={k:error(v['beta'],d) for k,v in fitted.items()}
        r=ref['tests'][i-6]['rmse']
        assert abs(errors['constant']-r['selected'])<1e-10
        diff=(m@fitted[best]['beta']-t).reshape(-1,75)
        base=(m@fitted['constant']['beta']-t).reshape(-1,75)
        per=(diff**2).mean(1)
        old=(base**2).mean(1)
        # Resample contiguous groups to preserve some within-drive dependence.
        rng=np.random.default_rng(112)
        blocks=np.array([[z.sum() for z in np.array_split(x,max(1,len(x)//10))] for x in [per,old]])
        ids=rng.integers(0,blocks.shape[1],(2000,blocks.shape[1]))
        sums=blocks[:,ids].sum(-1)
        interval=np.quantile(100*(1-np.sqrt(sums[0]/sums[1])),[.025,.975]).tolist()
        tests.append(dict(file=i,errors=errors,windows=len(old),wins=int((per<old).sum()),
            block_interval=interval,comparisons=[compare(k,v,errors[best],'rad/s') for k,v in r.items()
            if k!='nominal']))
        print(i,best,errors,interval,flush=True)
    Path('reports/yaw_residual.json').write_text(json.dumps(dict(best=best,models=fitted,tests=tests),
        allow_nan=False,indent=2))


if __name__=='__main__':
    main()
