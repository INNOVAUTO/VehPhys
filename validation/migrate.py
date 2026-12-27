"""Compare source tree to frozen v0.1, with no installed baseline dependency."""
import json
from pathlib import Path
from types import ModuleType
from zipfile import ZipFile
import sys
import torch
import vehphys as new
from vehphys.frames import Body, validate_tree, shift


def compare():
    old = ModuleType("frozen_core")
    sys.modules[old.__name__] = old
    with ZipFile("dist/vehphys_prototype-0.1.0-py3-none-any.whl") as z:
        exec(compile(z.read("vehphys/core.py"), "old_core.py", "exec"), old.__dict__)
    data = json.loads(Path("reports/evidence.json").read_text())["local"]
    assert old.LAYOUT == new.LAYOUT and data.keys() == new.LAYOUT.keys()
    results = {}
    cfg = dict(dt=.002, substeps=1)
    for name, row in data.items():
        x, u = (torch.tensor(row[k], dtype=torch.float64) for k in ("point","action"))
        def run(m):
            y = m.rollout(name, x, u.repeat(5,1), **cfg)
            assert y.valid.all()
            return (y.x, *m.linearize(name, x, u, **cfg))
        a, b = run(old), run(new)
        results[name] = [float((v-w).abs().max()) if v.numel() else None for v,w in zip(a,b)]
        assert all(torch.equal(v,w) for v,w in zip(a,b)), name
    return results


def test_frames():
    state = torch.tensor([[2.,3.,.8,7.,-.1,.4]],dtype=torch.float64,requires_grad=True)
    moved = shift(state,1.5,-.3)
    torch.testing.assert_close(shift(moved,-1.5,.3),state)
    assert torch.autograd.gradcheck(lambda x: shift(x,1.5,-.3), (state,))
    a = Body("tractor",None,(1.2,-1.6),1.6)
    b = Body("trailer","tractor",(-2.,),1.8)
    assert validate_tree([a,b]) == 2
    for bad in ([],[b],[a,a],[a,Body("bad","tractor",(1.,1.),2.)]):
        try:
            validate_tree(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


if __name__ == "__main__":
    test_frames()
    result = compare()
    Path("reports/migration.json").write_text(json.dumps(result,indent=2))
    print(len(result), "unchanged layouts, trajectories and Jacobians")
