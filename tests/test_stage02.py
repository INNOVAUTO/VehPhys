import pytest
import torch
from vehphys import Params, rhs, step, LAYOUT
from vehphys.surface import polar, surface_pose, local_pose, chart_rates, road_frame


def d(x):
    return torch.tensor(x,dtype=torch.float64)


def test_surface():
    s,y = d([[1,0,.2],[0,1,0]]),d([[.3,1,.1],[-1,0,.1]])
    origin = d([[1,2,3],[2,3,4]])
    heading, height = d([.8,-2]),d([1,2])
    pos,R = surface_pose(origin,s,y,height,heading)
    disp,angle = local_pose(origin,s,y,pos,R[...,0])
    torch.testing.assert_close(disp,d([[0,0,1],[0,0,2]]))
    torch.testing.assert_close(angle,heading)
    torch.testing.assert_close(torch.linalg.det(R),d([1,1]))
    rates,normal = chart_rates(s,y,3*s-2*y+.1*R[...,2])
    torch.testing.assert_close(rates,d([[3,-2],[3,-2]]))
    torch.testing.assert_close(normal,d([.1,.1]))
    with pytest.raises(ValueError):
        road_frame(s,s)
    assert torch.autograd.gradcheck(lambda a: road_frame(a,y),(s.requires_grad_(),))


def test_polar():
    x = d([[1,0,3,4,2,.2],[1,2,3,0,0,.1]])
    mapped,ok = polar(x)
    assert ok.tolist()==[True,False]
    torch.testing.assert_close(polar(mapped,True)[0][0],x[0])
    assert torch.autograd.gradcheck(lambda z:polar(z)[0],(x[0].requires_grad_(),))


@pytest.mark.parametrize("name",["W01","W02","D03","D05"])
def test_reverse(name):
    p = Params()
    spin = name in ("D05","W02")
    x = d([0,0,0,-8,0,0]+[-8/p.radius]*(len(LAYOUT[name][0].split())-6))
    u = d([0]*len(LAYOUT[name][1].split()))
    assert not step(name,x,u).valid
    cfg = dict(reverse=True,dt=.005,substeps=5)
    out = step(name,x,u,**cfg)
    assert out.valid
    torch.testing.assert_close(out.x[1:],x[1:])
    u[0]=.05
    if name.startswith("W"):
        u[1]=.05
    f = rhs(name,x,u,reverse=True)
    assert f.valid and f.dx[5] < 0
    if spin:
        x[6:] *= 1.08
        f = rhs(name,x,u,reverse=True)
        power = (p.m*(x[3:5]*f.dx[3:5]).sum()+p.iz*x[5]*f.dx[5]
                 +p.inertia*4/len(x[6:])*(x[6:]*f.dx[6:]).sum())
        assert power < 0
        assert not step(name,x,u,dt=.01,substeps=1,reverse=True).valid
    x[3]=-.2
    assert not step(name,x,u,**cfg).valid


def test_forward_linear_limit():
    for U in (5.,15.,25.):
        lin = rhs("D01",d([.0001,.00002]),d([.0001,U])).dx
        out = rhs("D03",d([0,0,0,U,.0001,.00002]),d([.0001,0,0]))
        torch.testing.assert_close(lin,out.dx[4:],atol=1e-9,rtol=1e-7)
