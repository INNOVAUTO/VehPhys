"""Independent numerical checks for the experimental models. Run via pytest explicitly."""
import math
import torch
from vehphys.research import yaw_pair, combine_yaw, shear_stress, contact_thrust
from vehphys.brake_world import brakes, balance, predict, rollout
from vehphys.world import Snapshot,advance


def test_midpoint_order():
    v = torch.tensor(12.,dtype=torch.double)
    # Independently assemble the affine generator from axle force derivatives.
    a = v.new_tensor([[-160000/(1500*12),32000/(1500*12)-12,80000*.02/1500],
                      [32000/(2500*12),-320000/(2500*12),96000*.02/2500],
                      [0,0,0]])
    ref = (a*.2).matrix_exp()[:2,-1]
    errors = []
    for n in (10,20,40):
        x = v.new_zeros(2)
        for _ in range(n):
            x,_ = yaw_pair(x,.02,v,dt=.2/n)
        errors.append(float((x-ref).norm()))
    assert all(3.9<b/c<4.1 for b,c in zip(errors,errors[1:]))


def test_joint_gradients():
    def f(x):
        d,v,k,s=x.unbind()
        state,kin=yaw_pair(x.new_zeros(2),d,v,k)
        return torch.stack((combine_yaw(state[1],kin,v,x[:2]),
                            contact_thrust(s,.25,1.,43000.,.006,2000.)/10000))
    x=torch.tensor([.02,13.,.93,.025],dtype=torch.double,requires_grad=True)
    assert torch.autograd.gradcheck(f,(x,))


def test_shear_limit():
    j=torch.tensor([0.,.01,1.],dtype=torch.double)
    y=shear_stress(j,40000,.01,1000)
    assert y[0]==0 and abs(y[-1]-40000)<1e-9
    assert abs(y[1]-40000*(1-math.exp(-1))-1000)<1e-8


def test_heat_balance():
    import random
    for temperature in (50.,420.,520.):
        x = torch.tensor([14.,temperature],dtype=torch.double)
        a=x.new_tensor(.18)
        g=x.new_tensor(.10+random.Random(41<<32).uniform(-.002,.002))
        d=brakes(x[0],a,g)
        f=d.clamp_max(65000*(1-.75*max(0,(temperature-300)/250)))
        result=balance(x,d,f)
        ref=advance(Snapshot(speed=14.,temperature=temperature),.18)
        torch.testing.assert_close(result,x.new_tensor([ref.speed,ref.temperature]))


def test_counterfactual_gradient():
    x=torch.tensor([12.,310.],dtype=torch.double)
    w=x.new_zeros(16)
    w[0]=.25
    w[3]=-.2
    a=x.new_full((5,),.25,requires_grad=True)
    g=x.new_full((5,),.10)
    assert torch.autograd.gradcheck(lambda u:rollout(x,u,g,w),(a,))
    assert torch.equal(rollout(x,a,g,w)[0],predict(x,a[0],g[0],w))
    assert torch.equal(x,x.new_tensor([12.,310.]))
