"""Separate zero-observation transfer from 10 mm calibration and extrapolation."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from validation.benchmarks import compare


def stress(j, p):
    s,k,n = p
    return -s*np.expm1(-(j/k)**n)


def fit(x,y,shape=False):
    def obj(p):
        return stress(x,p if shape else (*p,1))-y
    result=least_squares(obj,[45,7,1][:2+shape],bounds=([0,.05,.25][:2+shape],[200,100,3][:2+shape]))
    assert result.success
    return result.x if shape else np.r_[result.x,1.]


def posterior(j,y,prior):
    # Gaussian prior on strength and log length, fixed before the held-out suffix.
    # The 1 mm bins are correlated. Weight the entire prefix as one observation.
    centre=np.array([prior[0],np.log(prior[1])])
    def obj(p):
        err=stress(j,(p[0],np.exp(p[1]),1))-y
        return np.r_[err/(2*np.sqrt(len(y))), (p-centre)/[5,.8]]
    res=least_squares(obj,centre,bounds=([0,np.log(.05)],[200,np.log(100)]))
    assert res.success
    return np.array([res.x[0],np.exp(res.x[1]),1.])


def main():
    rows=json.loads(Path('reports/sand.json').read_text())['shear']
    curves=[(np.array(r['displacement_mm']),np.array(r['measured_kPa'])) for r in rows]
    scores=[]
    for i,(x,y) in enumerate(curves):
        train=[c for j,c in enumerate(curves) if i!=j]
        tx,ty=map(np.concatenate,zip(*train))
        pooled=fit(tx,ty)
        flexible=fit(tx,ty,True)
        assert np.allclose(stress(x,pooled),rows[i]['prediction_kPa'],rtol=3e-4)
        result=dict(test=rows[i]['test'],train=rows[i]['train'],pooled=pooled.tolist(),
                    flexible=flexible.tolist(),individual=[fit(*c).tolist() for c in train])
        rmse=lambda a:float(np.mean(a*a)**.5)
        result['zero']=compare('Generalized exponential vs fitted exponential',
                    rmse(stress(x,pooled)-y),rmse(stress(x,flexible)-y),'kPa')
        result['prefix']=[]
        for split in (5,10,15,20):
            t=x<split
            local=fit(x[t],y[t])
            adapted=posterior(x[t],y[t],pooled)
            def score(p):
                return rmse(stress(x[~t],p)-y[~t])
            result['prefix'].append(dict(mm=split,bins=int((~t).sum()),adapted=adapted.tolist(),
                local=local.tolist(),comparisons=[compare(name,score(p),score(adapted),'kPa')
                for name,p in [('Pooled fit',pooled),('Prefix-only fit',local)]]))
        scores.append(result)
        print(result['test'],result['zero']['reduction_percent'],
              [c['reduction_percent'] for c in result['prefix'][1]['comparisons']],flush=True)
    Path('reports/shear_transfer.json').write_text(json.dumps(scores,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
