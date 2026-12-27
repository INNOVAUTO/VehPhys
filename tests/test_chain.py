import pytest
import torch
from vehphys import rhs, Params
from vehphys.articulated import Trailer, chain


def test_chain_reduction_and_no_slip():
    x=torch.tensor([[1.,2.,.2,4.,.1,-.15],[1.,2.,.4,-3.,.2,.3]],dtype=torch.float64)
    u=x.new_zeros(2,2)
    torch.testing.assert_close(chain(x,u,[Trailer(0.,Params().trailer)])[0],rhs("A01",x,u).dx)
    torch.testing.assert_close(chain(x[:,:5],u,[])[0],rhs("K03",x[:,:5],u).dx)
    y=torch.cat((x,x.new_tensor([[.2],[-.1]])),-1)
    joints=[Trailer(-.6,6.),Trailer(-1.,3.)]
    d,pos,yaw=chain(y,u,joints)
    eps=1e-5
    vel=(chain(y+eps*d,u,joints)[1]-chain(y-eps*d,u,joints)[1])/(2*eps)
    lateral=-vel[...,0]*yaw.sin()+vel[...,1]*yaw.cos()
    assert lateral.abs().max()<1e-8
    assert torch.autograd.gradcheck(lambda z:chain(z,u,joints)[0],(y.requires_grad_(),))


def test_invalid():
    x=torch.zeros(6)
    x[5]=1.5
    with pytest.raises(ValueError):
        chain(x,torch.zeros(2),[Trailer(-1,5)])
    with pytest.raises(ValueError):
        Trailer(0,0)
