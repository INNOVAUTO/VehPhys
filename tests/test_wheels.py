import torch
import pytest
from vehphys.heavy import fleet, integrate
from vehphys.wheels import WheelGroup, rolling
from vehphys.terrain_ext import test_road as surface


@pytest.mark.parametrize('name', ['port','mine','farm','moon','mars'])
def test_balance(name):
    p = fleet(name)
    n = len(p.layout.axles)*2
    wheel = WheelGroup(.5, 90., 15000.)
    x = torch.tensor([0,0,.1,5,.1,.02]+[10.1]*n,dtype=torch.double)
    u = x.new_tensor([.02,.02]+[0.]*(n-2)+[100]*n)
    out = rolling(x,u,vehicle=p,wheel=wheel)
    assert out.valid and out.aux['contact_loss_W'] > 0
    power = p.mass*(x[3:5]@out.dx[3:5])+p.inertia*x[5]*out.dx[5]+wheel.inertia*(x[6:]@out.dx[6:])
    torch.testing.assert_close(power, x[6:]@u[n:] - out.aux['contact_loss_W'],atol=1e-7,rtol=1e-9)
    torch.testing.assert_close(out.aux['fz'].sum(), x.new_tensor(p.mass*p.gravity))
    assert (out.aux['fx_body'].hypot(out.aux['fy_body']) <= out.aux['mu']*out.aux['fz']+1e-6).all()


def test_rolling_grade_and_rejection():
    p = fleet('farm')
    x = torch.tensor([[0.,0,0,5,0,0,10,10,10,10]]*2,dtype=torch.double)
    u = x.new_zeros(2,8)
    u[1,2] = .01
    args = dict(vehicle=p,wheel=WheelGroup(.5,60,10000),road=surface(x,'plane',slope=.05))
    out = rolling(x,u,**args)
    assert abs(out.dx[0,3].item()+9.81*.05/(1+.05**2)**.5)<1e-9
    assert out.aux['slip'][0].abs().max()==0
    result = integrate(rolling,x,u,steps=2,**args)
    assert result.valid.tolist()==[True,False]
    assert torch.equal(result.x[1],x[1])


def test_rolling_torque_gradient():
    x = torch.tensor([1.13,.17,.04,5,.02,.01,10.,10.,10.,10.],dtype=torch.double)
    u = x.new_tensor([.02,.02,0,0,40,50,60,70],requires_grad=True)
    args = dict(vehicle=fleet('farm'),wheel=WheelGroup(.5,60,10000),road=surface(x,'thaw'))
    def value(a):
        out = integrate(rolling,x,a,steps=2,**args)
        assert out.valid
        return out.x[3]
    g = torch.autograd.grad(value(u),u)[0]
    h = x.new_tensor([0.]*4+[.01]*4)
    assert g[2:4].abs().max()==0 and g[4:].min()>0
    torch.testing.assert_close(g@h,(value(u+h)-value(u-h))/2,atol=1e-13,rtol=1e-5)
