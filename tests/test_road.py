import math
import pytest
import torch
from vehphys import Params,step,linearize
from vehphys.terrain import Road, road_rhs


def fixture():
    x=torch.tensor([0.,0.,0.,10.,0.,0.],dtype=torch.float64)
    y,s=torch.meshgrid(torch.arange(-4,5,dtype=x.dtype),torch.arange(-4,6,dtype=x.dtype),indexing="ij")
    return x,x.new_zeros(8),s,y,torch.ones_like(s)


def test_plane_gravity():
    x,u,s,y,g=fixture()
    road=Road(.08*s-.03*y,.9*g,.3*g,.5*g,(-4,-4),1.)
    for yaw in (0.,.7,-1.5):
        x[2]=yaw
        for gravity in (9.81,1.62,3.71):
            r=road_rhs(road,"W01",x,u,Params(g=gravity))
            assert r.valid
            expected=x.new_tensor([.08*math.cos(yaw)-.03*math.sin(yaw),-.08*math.sin(yaw)-.03*math.cos(yaw)])
            torch.testing.assert_close(r.aux["grade"],expected)
            torch.testing.assert_close(r.dx[3:5],-gravity*expected/math.sqrt(1+.08**2+.03**2))
            torch.testing.assert_close(r.aux["local_mu"],x.new_full((4,),.6))
            assert float(r.aux["fz"].sum())==pytest.approx(1500*gravity/math.sqrt(1+.08**2+.03**2))


def test_resample_and_reject():
    x,u,s,y,g=fixture()
    class Probe:
        def __init__(self):
            self.points=[]
        def sample(self,xy):
            self.points.append(xy.detach().clone())
            return Road(0*g,.95*g,.2*g,(s>=2).double(),(-4,-4),1.).sample(xy)
    road=Probe()
    u[4:]=-5000
    a=step("W01",x,u,road=road,dt=.1,substeps=2)
    assert a.valid and len(road.points)==9
    assert road.points[-1][0,0]>road.points[0][0,0]+.8
    wet=step("W01",x,u,road=Road(g,.95*g,.2*g,g,(-4,-4),1.),dt=.1,substeps=2)
    dry=step("W01",x,u,mu=.95,dt=.1,substeps=2)
    assert dry.x[3]<a.x[3]<wet.x[3]
    z=x.repeat(2,1)
    z[1,0]=3.6
    out=step("W01",z,u.repeat(2,1),road=road,dt=.1,substeps=2)
    assert out.valid.tolist()==[True,False]
    torch.testing.assert_close(out.x[1],z[1])
    with pytest.raises(ValueError):
        step("D03",x,u[:3],road=road)


def test_mirror_and_grad():
    x,u,s,y,g=fixture()
    u[4:]=-5000
    x[0]=.13
    left=Road(0*g,.9*g,.2*g,(y>0).double(),(-4,-4),1.)
    right=Road(0*g,.9*g,.2*g,(y<0).double(),(-4,-4),1.)
    a,b=[step("W01",x,u,road=r).x for r in (left,right)]
    assert a[-1]<0
    torch.testing.assert_close(a,b*x.new_tensor([1,-1,-1,1,-1,-1]))
    slope=.02*s
    slope.requires_grad_()
    road=Road(slope,.9*g,.2*g,0*g,(-4,-4),1.)
    v=step("W01",x,0*u,road=road).x[3]
    assert torch.autograd.grad(v,slope)[0].abs().sum()>0
    A,B=linearize("W01",x,0*u,road=road)
    assert torch.isfinite(A).all() and torch.isfinite(B).all()


def test_flat_wheel_speed():
    x,u,s,y,g=fixture()
    x=torch.cat((x,x.new_full((4,),31.25)))
    road=Road(0*g,.7*g,.1*g,0*g,(-4,-4),1.)
    u[:2]=.03
    a=step("W02",x,u,road=road)
    b=step("W02",x,u,mu=.7)
    assert a.valid and b.valid
    torch.testing.assert_close(a.x,b.x)
    with pytest.raises(ValueError):
        Road(0*g,g,g,2*g,(-4,-4),1.)
