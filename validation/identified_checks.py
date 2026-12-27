"""Independent checks for the second research iteration."""
import math
import torch
from vehphys.identified import scheduled_yaw, generalized_shear, capacity_step
from validation.yaw_residual import features


def test_streaming_implementation():
    torch.manual_seed(33)
    theta=torch.rand((3,100),dtype=torch.double)*.55-.25
    speed=torch.rand_like(theta)*10+8
    w=torch.randn(24,dtype=torch.double)*.05
    pred=scheduled_yaw(theta,speed,w)
    expected=features(theta,speed)@w
    torch.testing.assert_close(pred[:,25:].reshape(-1),expected,rtol=1e-10,atol=1e-12)
    torch.testing.assert_close(pred[:,:50],scheduled_yaw(theta[:,:50],speed[:,:50],w))


def test_schedule_gradient():
    theta=torch.tensor([.31,.23,.26,.27],dtype=torch.double,requires_grad=True)
    speed=torch.tensor([6.,7.,9.,9.],dtype=torch.double,requires_grad=True)
    w=torch.linspace(.01,.03,24,dtype=torch.double,requires_grad=True)
    assert torch.autograd.gradcheck(scheduled_yaw,(theta,speed,w))


def test_contact_gradient():
    x=torch.tensor([.015,43000,.007,.85],dtype=torch.double,requires_grad=True)
    def response(q):
        return generalized_shear(*q.unbind())/1000
    assert torch.autograd.gradcheck(response,(x,))
    j=torch.tensor([0.,.007],dtype=torch.double)
    torch.testing.assert_close(generalized_shear(j,43000,.007,1.),43000*(1-(-j/.007).exp()))


def test_capacity_branches():
    x=torch.tensor([[10.,40.],[10.,480.]],dtype=torch.double)
    a=x.new_tensor([.10,.10],requires_grad=True)
    g=x.new_tensor([.10,.10])
    coeff=x.new_tensor([45500.,-195.])
    y=capacity_step(x,a,g,coeff)
    assert y[0,0]==x[0,0] and y[1,0]>x[1,0]
    assert torch.autograd.gradcheck(lambda u:capacity_step(x,u,g,coeff),(a,))
    force=60000*9.81*.085/math.hypot(1,.1)*.90-120000*(y[:,0]-x[:,0])
    heat=force*.25*(x[:,0]+y[:,0])
    torch.testing.assert_close(heat,180000*(y[:,1]-x[:,1])+125*(y[:,1]-25),atol=1e-6,rtol=1e-9)
