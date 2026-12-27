"""Long-horizon constant turn and 23-model finite-step smoke."""
from pathlib import Path
import json
import math
import torch
from vehphys import step,LAYOUT
from validation.verify import example

if __name__=='__main__':
    torch.set_num_threads(1)
    x=torch.zeros((16,4),dtype=torch.double)
    x[:,3]=10.
    u=x.new_tensor([0.,.1]).expand(16,2)
    for _ in range(10000):
        o=step('G03',x,u,dt=.01,substeps=1)
        assert o.valid.all()
        x=o.x
    expected=x.new_tensor([100*math.sin(10),100*(1-math.cos(10)),10,10])
    err=float((x-expected).abs().max())
    assert err<1e-7
    for k in LAYOUT:
        a,b=example(k)
        trial=step(k,a,b,dt=.001)
        assert trial.valid and torch.isfinite(trial.x).all(),k
    result=dict(horizon=10000,batch=16,turn_max_error=err,models=list(LAYOUT))
    Path('reports/endurance12.json').write_text(json.dumps(result))
    print(result)
