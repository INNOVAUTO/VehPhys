import torch
from vehphys.coupled import advance


def fixture():
    x=torch.zeros(2,10,dtype=torch.double)
    x[:,3]=8
    x[:,6:]=25
    return x,x.new_zeros(2,14),x.new_zeros(2,4,2),x.new_zeros(2,8),x.new_zeros(2,4)


def test_static_and_hole():
    x,z,f,u,road=fixture()
    road[1,0]=-.1
    f[1,0]=100
    out=advance(x,z,f,u,road)
    assert not out.ride[0].any()
    assert not out.force.any()
    torch.testing.assert_close(out.load[0].sum(),x.new_tensor(1500*9.81))
    assert out.load[1,0]==0
    torch.testing.assert_close(out.ride[1,10],-.0005*out.load[0,0]/40)
    assert out.dissipation[1,0]>0


def test_left_right_and_pitch():
    x,z,f,u,road=fixture()
    u[:,0:2]=x.new_tensor([[.02,.02],[-.02,-.02]])
    u[:,4:]=-60
    for _ in range(20):
        o=advance(x,z,f,u,road)
        assert (o.dissipation>=-1e-10).all()
        x,z,f=o.planar,o.ride,o.force
    assert x[0,5]>0 and z[0,1]>0 and z[0,2]>0
    torch.testing.assert_close(o.load[0],o.load[1,[1,0,3,2]])
    assert o.load[0,0]<o.load[0,1]
    assert o.load[0,:2].sum()>1500*9.81*1.6/2.8


def test_gradient():
    x,z,f,u,road=fixture()
    road.requires_grad_()
    u[:,:2]=.03
    y=advance(x,z,f,u,road)
    grad=torch.autograd.grad(y.ride[...,10].sum(),road)[0]
    torch.testing.assert_close(grad[:,0],x.new_full((2,),.0005*190000/40))
