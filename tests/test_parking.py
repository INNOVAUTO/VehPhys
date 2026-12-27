import math
import torch
import pytest
from vehphys.parking import ackermann,skid,tricycle,implicit_lateral,delayed_bicycle
from vehphys import rhs, Params


def t(v):
    return torch.tensor(v,dtype=torch.double)


def test_ackermann_common_center():
    d=t([-.22,0.,.22])
    l,r=ackermann(d).unbind(-1)
    torch.testing.assert_close(l,-r.flip(0))
    radius=2.8/d[-1].tan()
    torch.testing.assert_close(2.8/l[-1].tan()+.8,radius)
    torch.testing.assert_close(2.8/r[-1].tan()-.8,radius)


def test_implicit_balance():
    x=t([.3,.04])
    for v in (0.,1e-10,.3,1.,12.):
        u=t([.05,v])
        out=implicit_lateral(x,u)
        assert out.valid
        if v>0:
            f=rhs('D01',out.x,u,Params(min_speed=1e-12))
            torch.testing.assert_close(out.x-x,.02*f.dx)
        else:
            torch.testing.assert_close(out.x,0*x)
    assert not implicit_lateral(x,t([.03,-1])).valid
    assert torch.autograd.gradcheck(lambda u:implicit_lateral(x,u).x,(t([.04,.1]).requires_grad_(),))


def test_delay():
    x=t([0,0,0,1,0])
    q=t([0,0])
    d=t([0,.3]).requires_grad_()
    for i in range(3):
        o,q=delayed_bicycle(x,q,d)
        assert o.valid
        x=o.x
        if i<2:
            assert x[-1]==0
    expected=1-math.exp(-.02/.15)
    assert float(x[-1].detach())==pytest.approx(.3*expected)
    assert torch.autograd.grad(x[-1],d)[0][1]==pytest.approx(expected)
    o,new=delayed_bicycle(x,q,t([0,float('nan')]))
    assert not o.valid and torch.equal(q,new)


def test_tricycle_and_skid():
    v,d=t([3.,-.15])
    o=tricycle(t([0]*6),torch.stack((v,d)))
    assert (o.dx[5]-o.dx[4])*.32==pytest.approx(1.3*o.dx[2])
    assert o.dx[3]*.32*d.cos()==pytest.approx(v)
    y=t([0.,0.,.6])
    cmd=t([2.,4.])
    torch.testing.assert_close(skid(y,cmd,left_icr=.8,right_icr=-.8).dx,rhs('B04',y,cmd).dx)
    q=skid(y,cmd,offset=.3)
    assert q.aux['vy']+.3*q.dx[2]==pytest.approx(0.)
