import math
import pytest
import torch
from vehphys.soil import Soil, initial, deform, climate
from vehphys.components import soil_stress


def test_pressure_inverse_and_shear():
    p=torch.tensor([[0.,12000.,48000.]],dtype=torch.double)
    d=p.new_zeros(1,3,2)
    d[...,0]=.03
    s=Soil()
    o=deform(initial(p),p,d,s)
    normal,tau=soil_stress(o.depth,d[...,0],s.width,s.kc,s.kphi,s.exponent,s.cohesion,s.phi,s.shear_length)
    torch.testing.assert_close(normal,p)
    torch.testing.assert_close(o.stress[...,0],-tau)
    assert not o.stress[...,1].any()
    assert ((o.stress*d).sum(-1)<=0).all()


def test_reload_isolation_and_rollback():
    p=torch.full((2,3,4),35000.,dtype=torch.double)
    p[1]=0
    h=initial(p)
    loaded=deform(h,p,h.shear)
    branch=loaded.state.fork()
    branch.peak[1]=1000
    assert not h.peak.any() and not loaded.state.peak[1].any()
    released=deform(loaded.state,p*0,h.shear)
    torch.testing.assert_close(released.depth,.8*loaded.depth)
    assert not released.stress.any()
    reload=deform(released.state,p*.5,h.shear)
    torch.testing.assert_close(reload.depth,.9*loaded.depth)
    heavy=deform(reload.state,p*2,h.shear)
    assert (heavy.depth[0]>loaded.depth[0]).all()
    repeat=deform(h,p,h.shear)
    assert torch.equal(loaded.depth,repeat.depth)


def test_mirror_gravity_and_gradient():
    p=torch.tensor([[1000.,3000.],[2000.,4000.]],dtype=torch.double,requires_grad=True)
    j=p.new_full((2,2,2),.01)
    s=initial(p)
    a=deform(s,p,j)
    b=deform(s,p.flip(1),-j)
    torch.testing.assert_close(a.stress,-b.stress.flip(1))
    moon=deform(s,p*(1.62/9.81),j)
    torch.testing.assert_close(moon.depth,a.depth*(1.62/9.81)**(1/1.1))
    assert torch.autograd.gradcheck(lambda x:deform(s,x,j).depth,(p,))
    with pytest.raises(ValueError):
        deform(s,-p,j)


def test_climate():
    T=torch.tensor([[-15.,0.,15.]])
    a=torch.ones_like(T)
    m,z=climate(T,a,0*a,a,.08)
    assert (m[:,1:]>m[:,:-1]).all()
    assert z[0,0]>z[0,1]>z[0,2]
    dry,_=climate(T,a,0*a,0*a,.08)
    assert (m<dry).all()
    with pytest.raises(ValueError):
        climate(T,a,a,a,.08)
    with pytest.raises(ValueError):
        Soil(recovery=2.)
