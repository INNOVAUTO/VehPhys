"""One nominal stress, four measured shear curves. Leave out an entire test."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
import torch
from vehphys.research import shear_stress,contact_thrust
from validation.benchmarks import compare


def main():
    data = json.loads(Path('reports/sand.json').read_text())['shear']
    results=[]
    for row in data:
        train = [r for r in data if r['test'] != row['test']]
        assert set(row['train']) == {r['test'] for r in train}
        def errors(p,r):
            t,k,peak = p
            q = np.asarray(r['displacement_mm'])/k
            return -t*np.expm1(-q)+peak*q*np.exp(1-q)-r['measured_kPa']
        def residual(p):
            return np.concatenate([errors(p,r)/len(r['measured_kPa'])**.5 for r in train])
        fits=[least_squares(residual,[40,k,5],bounds=([0,.05,0],[200,100,200])) for k in (1,5,20)]
        best=min(fits,key=lambda r:r.cost)
        assert best.success
        t,k,peak = best.x
        args = (t*1000,k/1000,peak*1000)
        j = torch.tensor(row['displacement_mm'],dtype=torch.double)/1000
        pred = shear_stress(j,*args).numpy()/1000
        err = pred - row['measured_kPa']
        np.testing.assert_allclose(err,errors(best.x,row),atol=1e-10)
        ref = np.sqrt(np.mean((np.array(row['prediction_kPa'])-row['measured_kPa'])**2))
        rmse = float(np.mean(err**2)**.5)
        # Dimensionless 3% slip at 1 m length stays inside the calibration interval.
        slip = torch.tensor(.03,dtype=torch.double,requires_grad=True)
        force = contact_thrust(slip,.25,1.,*args,cells=512)
        g = torch.autograd.grad(force,slip)[0].item()
        def integral(s):
            q=s/args[1]
            return .25*(args[0]*(1+np.expm1(-q)/q)+args[2]*np.e*(1-(1+q)*np.exp(-q))/q)
        exact = integral(.03)
        diff = (integral(.030001)-integral(.029999))/2e-6
        assert abs(force.item()-exact)/exact < 1e-4 and abs(g-diff)/max(1,abs(diff))<.001
        entry=compare(row['test'],float(ref),rmse,'kPa')
        entry.update(train=row['train'],params_SI=list(args),force_N=force.item(),
                     force_error_N=force.item()-exact,gradient=g,analytic_fd=diff)
        results.append(entry)
        print(row['test'],entry['reduction_percent'],entry['passed'],flush=True)
    Path('reports/contact_fit.json').write_text(json.dumps(results,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
