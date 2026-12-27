"""Read the frozen artifacts without importing their code in the working tree."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
import io
import torch
from vehphys import LAYOUT, step


def audit():
    base=Path("dist/VehPhys-1.0.0.zip")
    digest=hashlib.sha256(base.read_bytes()).hexdigest()
    assert digest=='1b9c8c8cb15748a1a635c22d4e348a88211ffbd86dfc3dcd520879003fddacc2'
    with ZipFile(base) as z:
        def read(name):
            return z.read('VehPhys-1.0.0/'+name)
        wheel=ZipFile(io.BytesIO(read('dist/vehphys_prototype-1.0.0-py3-none-any.whl')))
        files=[n for n in wheel.namelist() if n.startswith('vehphys/') and n.endswith('.py')]
        assert z.testzip() is None and wheel.testzip() is None
        assert all(read(n)==wheel.read(n) for n in files)
        frozen=json.loads(read('reports/evidence.json'))['local']
        order=json.loads(read('reports/order.json'))
        assert set(frozen)==set(order)==set(LAYOUT)
        for name in ['equations','solvers','core','registry']:
            n='vehphys/'+name+'.py'
            assert read(n)==Path(n).read_bytes()
        report=dict(archive_sha256=digest,wheel_sources=len(files),models={})
    for k in LAYOUT:
        x,u=[torch.tensor(frozen[k][key],dtype=torch.double) for key in ('point','action')]
        dt=.0005 if k in ('W02','D05','L02') else .005
        a=torch.cat([x,u])
        def f(z):
            out=step(k,z[:len(x)],z[len(x):],dt=dt,substeps=1)
            assert out.valid and not out.saturated
            return out.x
        J=torch.autograd.functional.jacobian(f,a,vectorize=True)
        h=1e-5
        F=torch.stack([(f(a+e)-f(a-e))/(2*h) for e in torch.eye(len(a),dtype=a.dtype)*h],1)
        err=((F-J).abs()/(1+F.abs())).max().item()
        assert err<1e-6,(k,err)
        report['models'][k]=dict(dt=dt,scaled_jacobian_error=err,entries=J.numel(),
            archive_endpoint=order[k]['errors'][-1],duration=order[k]['duration'])
    return report


if __name__=='__main__':
    data=audit()
    print(len(data['models']),sum(r['entries'] for r in data['models'].values()),max(r['scaled_jacobian_error'] for r in data['models'].values()))
    Path('reports/audit_v1.json').write_text(json.dumps(data,indent=2,allow_nan=False))
