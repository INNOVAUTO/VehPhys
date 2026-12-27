"""Independent analytical checks, no claim of measured terrain."""
import json
from pathlib import Path
import numpy as np
import torch
from vehphys import step, Params, rollout
from vehphys.terrain import Road
from validation.soil06 import compare


def check():
    p=Params()
    y,x=torch.meshgrid(torch.arange(-3.,4.,dtype=torch.double),torch.arange(-4.,8.,dtype=torch.double),indexing='ij')
    one=torch.ones_like(x)
    errors={}
    for slope in [-.08,0,.08]:
        road=Road(slope*x,one,one,0*one,(-4,-3),1.)
        state=x.new_tensor([0,0,0,10,0,0])
        act=x.new_tensor([0]*4+[-750]*4)
        out=step('W01',state,act,road=road,dt=.25,substeps=8)
        assert out.valid and not out.saturated
        a=-3000/p.m-p.g*slope/np.hypot(1,slope)
        errors[str(slope)]=abs(float(out.x[3])-10-a*.25)
    assert max(errors.values())<1e-9
    w=2*np.pi*np.array([1.,3.,9.])
    # Frequency-domain input at the tire, zero active force.
    z=p.ks+1j*w*p.cs
    H=p.kt*z/((z-p.ms*w*w)*(z+p.kt-p.mu_mass*w*w)-z*z)
    t=np.arange(5000)*.002
    wave=torch.from_numpy(.002*np.sin(t[:,None]*w))
    track=rollout('V01',x.new_zeros((3,4)),torch.stack([wave,0*wave],-1),dt=.002,substeps=1)
    assert track.valid.all()
    gain=2*abs((track.x[1:,:,0].numpy()[-2000:]*np.exp(-1j*t[-2000:,None]*w)).mean(0))/.002
    np.testing.assert_allclose(gain,abs(H),rtol=.005)
    return dict(brake_grade_error_mps=errors,road_hz=(w/2/np.pi).tolist(),
                ideal=abs(H).tolist(),measured_in_sim=gain.tolist(),
                scm_bias=[r['endpoint_bias'] for r in compare(json.loads(Path('reports/rig06.json').read_text()))])


if __name__=='__main__':
    result=check()
    Path('reports/scenarios07.json').write_text(json.dumps(result,indent=2))
    print(result)
