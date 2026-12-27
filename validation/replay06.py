"""Replay W01 per-wheel forces in the decoupled planar limit of LFDM 18."""
from pathlib import Path
import io
import math
import json
import subprocess
import os
import torch
import numpy as np
from vehphys import step, rhs


def compare(executable):
    x=torch.tensor([[0.,0.,0.,s,0.,0.] for s in (8.,15.,22.)],dtype=torch.float64)
    inputs=[]
    refs=[]
    for k in range(100):
        angle=.04*math.sin(2*math.pi*(k+.5)/100)
        u=x.new_tensor([angle,angle,0,0,-200,-50,-200,-50]).repeat(3,1)
        out=rhs("W01",x,u,mu=.8)
        assert out.valid.all()
        c,s=u[:,:4].cos(),u[:,:4].sin()
        fx,fy=out.aux["fx"],out.aux["fy"]
        inputs.append(torch.cat((x[:,2:],c*fx-s*fy,s*fx+c*fy),1))
        refs.append(out.dx[:,[0,1,3,4,5]])
        y=step("W01",x,u,dt=.01,substeps=2,mu=.8)
        assert y.valid.all()
        x=y.x
    buffer=io.StringIO()
    np.savetxt(buffer,torch.cat(inputs).numpy(),fmt="%.17g")
    result=subprocess.run([str(executable),"replay"],input=buffer.getvalue(),text=True,
                          capture_output=True,timeout=30,check=True)
    native=np.loadtxt(io.StringIO(result.stdout))
    ref=torch.cat(refs).numpy()
    assert native.shape==ref.shape==(300,5)
    delta=np.abs(native-ref)
    assert np.isfinite(delta).all() and delta.max()<1.e-9
    return dict(samples=len(delta),columns=["dX","dY","du","dv","dr"],max_abs=delta.max(0).tolist())


if __name__=="__main__":
    r=compare(Path("build/lf_native")/("probe.exe" if os.name=="nt" else "probe"))
    print(r)
    Path("reports/lf_replay.json").write_text(json.dumps(r,indent=2))
