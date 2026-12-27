import torch
import pytest
from vehphys.actuators import Settings, initial, update


def test_delay_and_gradient():
    w=torch.zeros(4,dtype=torch.double)
    c=w.new_tensor([.01]*4+[50.]*4+[0.]*4,requires_grad=True)
    state=initial(w)
    for _ in range(2):
        out=update(state,c,w,.01)
        assert not out.action.any()
        state=out.state
    out=update(state,c,w,.01)
    assert (out.action[:4]>0).all() and (out.action[4:]==50).all()
    assert torch.autograd.grad(out.action.sum(),c)[0][0]>0


def test_heat_balance_fade():
    p=Settings(delay_steps=0)
    w=torch.tensor([[30.,-30.,20.,-20.],[30.,-30.,20.,-20.]],dtype=torch.double)
    s=initial(w,p)
    s.temperature[1]=600.
    c=w.new_tensor([[1.]*4+[800.,-800.,0.,0.]+[0.,0.,2000.,2000.]]*2)
    y=update(s,c,w,.01,p)
    assert (y.action[:,:4] <= .012).all()
    torch.testing.assert_close(y.battery,y.wheel+y.loss+y.heat)
    torch.testing.assert_close(y.heat,p.capacity*(y.state.temperature-s.temperature)+y.cooling)
    torch.testing.assert_close(y.friction[1,2:],p.min_fraction*y.friction[0,2:])
    assert (y.loss>=0).all() and (y.heat>=0).all()
    assert (y.battery[:,2:]<0).all()
    with pytest.raises(ValueError):
        update(s,-c,w,.01,p)


def test_zero_speed_no_brake_energy():
    p=Settings(delay_steps=0)
    w=torch.zeros(4)
    y=update(initial(w,p),torch.ones(12),w,.01,p)
    assert not (y.battery.any() or y.wheel.any() or y.heat.any() or y.action[4:].any())
