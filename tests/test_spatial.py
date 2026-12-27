import torch
from vehphys.spatial import body_rhs, solve_inertia
import pytest


def test_full_inertia():
    I = torch.tensor([[3.,.3,.5],[.3,4.,-.4],[.5,-.4,5.]],dtype=torch.float64)
    expected = I.new_tensor([[1.,2.,3.],[-.6,0.,.3]])
    torque = expected @ I.mT
    torch.testing.assert_close(solve_inertia(I,torque),expected)
    assert torch.autograd.gradcheck(lambda t:solve_inertia(I,t),(torque.requires_grad_(),))
    with pytest.raises(ValueError):
        solve_inertia(I*0.,torque)


def test_energy_and_frame():
    torch.manual_seed(2026)
    def t(*shape):
        return torch.randn(*shape,dtype=torch.float64)
    v, w, p, f = t(6,3),t(6,3),t(6,4,3),t(6,4,3)
    R = torch.eye(3,dtype=v.dtype).expand(6,3,3)
    I = v.new_tensor([1.,2.,2.5]).diag().expand(6,3,3)
    g = v.new_tensor([0.,0.,-9.81])
    dp,dR,dv,dw = body_rhs(R,v,w,5.,I,p,f,g)
    torch.testing.assert_close(R.mT@dR+dR.mT@R,torch.zeros_like(R))
    work = (f*(v[:,None,:]+torch.linalg.cross(w[:,None,:],p))).sum((-1,-2))
    kinetic = 5*(dv*v).sum(-1)+(w*(I@dw[...,None]).squeeze(-1)).sum(-1)
    torch.testing.assert_close(kinetic-5*(dp*g).sum(-1),work)


def test_standing():
    R = torch.eye(3,dtype=torch.float64)
    o = R.new_zeros(3)
    p = R.new_tensor([[1.,1.,0.],[1.,-1.,0.],[-1.,1.,0.],[-1.,-1.,0.]])
    g = R.new_tensor([0.,0.,-9.81])
    rates = body_rhs(R,o,o,4.,R,p,(-g).expand_as(p),g)
    for value in rates:
        torch.testing.assert_close(value,torch.zeros_like(value))
