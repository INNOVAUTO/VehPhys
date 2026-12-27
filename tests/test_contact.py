from pathlib import Path
import json
import pytest
import torch
from vehphys.contact import brush, transient
from vehphys.equations import tire_force


def test_grid():
    report=json.loads((Path(__file__).resolve().parents[1]/"reports/brush_reference.json").read_text())
    z,s,a,fx,fy,error=torch.tensor(report["grid"],dtype=torch.float64).T
    actual=brush(torch.stack((1e5*s,-4e4*a.tan()),-1),.8*z)
    torch.testing.assert_close(actual,torch.stack((fx,fy),-1))
    assert error.abs().max()<.001
    mask=(s==0)&(z>0)
    torch.testing.assert_close(actual[mask,1],tire_force(a[mask],40000.,.8*z[mask],"fiala"))
    assert ((actual[:,0]*s-actual[:,1]*a.tan())>=0).all()


def test_grad_and_limits():
    q=torch.tensor([[0.,0.],[10.,-80.],[9000.,200.]],dtype=torch.float64,requires_grad=True)
    assert torch.autograd.gradcheck(lambda x:brush(x,1200.),(q,))
    assert torch.autograd.gradcheck(lambda x:transient(torch.zeros_like(x),x,10000.,3.,.002).force,(q,))
    assert torch.equal(brush(q,0.),torch.zeros_like(q))
    with pytest.raises(ValueError):
        brush(q,-1.)


def test_work_at_stop_reversal_and_liftoff():
    g=torch.Generator().manual_seed(403)
    prev=torch.zeros(64,2,dtype=torch.float64)
    for speed in (12.,2.,0.,0.,-2.,-12.):
        w=torch.randn(prev.shape,generator=g,dtype=prev.dtype)
        cap=torch.rand(64,generator=g,dtype=prev.dtype)*4000
        out=transient(prev,w,cap,speed,.01)
        assert (out.force.norm(dim=-1)<=cap+1e-10).all()
        assert out.dissipation.min()>=-1e-11
        prev=out.force
    zero=torch.zeros_like(prev)
    hold=transient(prev,zero,5000.,0.,.01,creep=0)
    torch.testing.assert_close(hold.force,prev)
    lifted=transient(prev,zero,0.,0.,.01)
    assert not lifted.force.any() and not lifted.energy.any()
    assert (lifted.dissipation>=0).all()


def test_relaxation_order():
    x=torch.tensor([.1,-.2],dtype=torch.float64)
    target=x*x.new_tensor([1e5,4e4])/10
    exact=target*(1-torch.exp(x.new_tensor(-1.)))
    errors=[]
    for n in (8,16,32,64):
        f=torch.zeros_like(x)
        for _ in range(n):
            f=transient(f,x,4000.,10.,.035/n,creep=0).force
        errors.append((f-exact).norm())
    assert all(1.9<a/b<2.1 for a,b in zip(errors,errors[1:]))
