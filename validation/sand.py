"""Measured plate and shear comparisons, restricted to the published geometry."""
import json
from pathlib import Path
import math
import numpy as np
from scipy.optimize import least_squares
import torch
from vehphys.soil import Soil, initial, deform
from validation.sand_data import curves, read, REF, ARCHIVES


def bin_curve(x,y,lo,hi):
    # Equal weight per displacement bin rather than per data acquisition sample.
    out=[]
    for j in range(lo,hi):
        selected=(x>=j/1000)&(x<(j+1)/1000)
        if selected.any():
            out.append([np.median(x[selected]),np.median(y[selected])])
    return np.asarray(out)


def score(pred,y):
    r=pred-y
    return dict(rmse_kPa=float(np.mean(r*r)**.5/1000),mae_kPa=float(abs(r).mean()/1000),
                bias_kPa=float(r.mean()/1000))


def fit(rows,shear=False):
    def predict(u,x):
        a,b=np.exp(u)
        if shear:
            return -a*np.expm1(-x/b)
        return a*(x/.04)**b
    def residual(u):
        return np.concatenate([(predict(u,x)-y)/len(y)**.5 for x,y in rows])
    guess=[60000,.01] if shear else [100000,1.]
    sol=least_squares(residual,np.log(guess))
    assert sol.success
    a,b=np.exp(sol.x)
    return a,b


def evaluate(z,p,a,n):
    model=Soil(kc=0.,kphi=a/.04**n,exponent=n)
    load=torch.from_numpy(np.maximum(p,0)).reshape(1,-1)
    state=initial(load)
    inv=deform(state,load,torch.zeros_like(state.shear),model).depth.numpy()[0]
    pred=model.kphi*z**n
    return dict(pressure_at_40mm_Pa=a,exponent=n,modulus_SI=model.kphi,
        inverse_rmse_mm=float(np.mean((inv-z)**2)**.5*1000),**score(pred,p),
        prediction_kPa=(pred/1000).tolist())


def main():
    plate={name:bin_curve(x,y,5,75).T for name,x,y in curves('plate_sinkage')}
    result=dict(revision=REF,checksums={k:v[-1] for k,v in ARCHIVES.items()},plate=[],shear=[])
    for method,count in [(1,6),(2,4)]:
        ids=[f'method_Method {method}_test_{j}' for j in range(1,count+1)]
        z,p=plate[ids[-1]]
        assert len(z)==70
        row=dict(test=ids[-1],train=ids[:-1],depth_mm=(z*1000).tolist(),measured_kPa=(p/1000).tolist())
        row['fit']=evaluate(z,p,*fit([plate[k] for k in ids[:-1]]))
        row['default']=evaluate(z,p,(3000/.3+700000)*.04**1.1,1.1)
        print(ids[-1],row['fit']['rmse_kPa'],row['default']['rmse_kPa'],row['fit']['inverse_rmse_mm'])
        result['plate'].append(row)
    shear={name:bin_curve(x,y,0,40).T for name,x,y in curves('shear')}
    assert all(t['scalars']['Normal_Stress']==93 for t in read('shear')['tests'])
    for test,(j,tau) in shear.items():
        train=[k for k in shear if k!=test]
        limit,K=fit([shear[k] for k in train],True)
        model=Soil(cohesion=0.,phi=math.atan(limit/93000),shear_length=K)
        pressure=torch.full((1,len(j)),93000.,dtype=torch.double)
        state=initial(pressure)
        delta=torch.zeros_like(state.shear)
        delta[0,:,0]=torch.from_numpy(j)
        pred=-deform(state,pressure,delta,model).stress.numpy()[0,:,0]
        np.testing.assert_allclose(pred,-limit*np.expm1(-j/K),rtol=1e-10)
        row=dict(test=test,train=train,limit_Pa=limit,K_m=K,
                 displacement_mm=(j*1000).tolist(),prediction_kPa=(pred/1000).tolist(),
                 measured_kPa=(tau/1000).tolist(),**score(pred,tau))
        print(test,row['rmse_kPa'],limit,K)
        result['shear'].append(row)
    Path('reports/sand.json').write_text(json.dumps(result,allow_nan=False,indent=2))


if __name__=='__main__':
    main()
