import math
import json
from pathlib import Path
import pytest
import torch
import vehphys as vp
from vehphys.chassis import spatial_car,roll_bicycle
from vehphys.heavy import fleet
from vehphys.wheels import WheelGroup
from vehphys.terrain_ext import test_road as road
from vehphys.drive import drive_step,allocate,lugre
from vehphys.actuators import initial,Settings


def vec(a):
    return torch.tensor(a,dtype=torch.double)


def pose():
    return vec([0,0,.55,0,0,0,10,0,0,0,0,0]+[31.25]*4)


@pytest.mark.parametrize('key',vp.MODEL_IDS)
def test_interface(key):
    if key in vp.LAYOUT:
        ref=json.loads(Path('reports/evidence.json').read_text())['local'][key]
        x,u=vec(ref['point']),vec(ref['action'])
    else:
        fixtures={
            'G05':([0]*4,[1,2]),'K07':([0]*7,[1,.1]),'D06':([0]*2,[.01,2]),
            'D08':([0]*4,[.01,12]),'W04':(pose().tolist(),[0]*8),
            'A03':([0,0,0,0,5,0,0,0],[0]*5),'A05':([0,0,0,5,0,0],[0]*24),
            'A06':([0]*4,[2,.1]),'B01':([0]*6,[2,.1]),'B05':([0]*3,[1,2]),
            'B06':([0,0,0,2,0,0],[2.1,2.1])}
        x,u=map(vec,fixtures[key])
    m=vp.get_model(key)
    assert len(m.states)==len(x) and len(m.inputs)==len(u)
    z=m.step(x,u,dt=.0001,substeps=1)
    assert z.valid and torch.isfinite(z.x).all()
    if key in vp.LAYOUT:
        torch.testing.assert_close(z.x,vp.step(key,x,u,dt=.0001,substeps=1).x)
    else:
        seq=m.rollout(x.repeat(2,1),u.repeat(2,2,1),dt=.0001,substeps=1)
        assert seq.valid.all()
        torch.testing.assert_close(seq.x[1,1],z.x)
        A,B=m.linearize(x,u,dt=.0001,substeps=1)
        assert A.shape==(len(x),len(x)) and B.shape==(len(x),len(u))
        assert torch.isfinite(A).all() and torch.isfinite(B).all()


def test_spatial_flat_power():
    x=pose()
    u=x.new_zeros(8)
    original=spatial_car(x,u)
    torch.testing.assert_close(original.dx,vec([10]+[0]*15),atol=1e-10,rtol=1e-9)
    x[7:12]=vec([.11,-.04,.02,.01,.07])
    u[:2]=.024
    u[4:]=60.
    x[12:]+=1.
    out=spatial_car(x,u)
    assert out.valid and out.aux['dissipation']>0
    p=vp.Params()
    rate=p.m*(x[6:9]@out.dx[6:9])+p.m*p.g*out.dx[2]
    rate+=vec([640,2200,p.iz])@(x[9:12]*out.dx[9:12])+p.inertia*(x[12:]@out.dx[12:])
    # Vertical preload balances gravity and has no static pitch or roll moment.
    rate-=p.m*p.g*out.dx[2]
    torch.testing.assert_close(rate,u[4:]@x[12:]-out.aux['dissipation'],rtol=1e-10,atol=1e-7)


def test_spatial_slope_and_guard():
    x=pose()
    g,b=.012,-.009
    field=road(x,'plane',slope=g,bank=b)
    out=spatial_car(x,x.new_zeros(8),road=field)
    n=vec([-g,-b,1])
    torch.testing.assert_close(out.aux['normal'],(n/n.norm()).expand(4,3))
    x[2]+=.2
    m=vp.get_model('W04')
    r=m.rollout(x,x.new_zeros(2,8),dt=.001)
    assert not r.valid.any()
    torch.testing.assert_close(r.x,x.expand(3,16))
    assert not m.step(pose(),x.new_zeros(8),dt=.02,substeps=1).valid


def test_spatial_derivative():
    m=vp.get_model('W04')
    x=pose()
    u=vec([.02,.02,0,0,30,30,-20,-20])
    A,B=m.linearize(x,u,dt=.001)
    d=vec([.03,-.02,.005,.01,.005,.02,.1,.02,.01,.03,.02,.03,.2,.1,.2,.3])
    e=u*.3
    h=1e-5
    fd=(m.step(x+h*d,u+h*e,dt=.001).x-m.step(x-h*d,u-h*e,dt=.001).x)/(2*h)
    torch.testing.assert_close(A@d+B@e,fd,atol=1e-8,rtol=1e-6)
    cf=x.new_tensor(80000.,requires_grad=True)
    z=spatial_car(x,u,p=vp.Params(cf=cf))
    assert torch.autograd.grad(z.dx[7],cf)[0]>0


def test_roll_and_limit():
    u=vec([.03,12.])
    x=vec([.05,.08,0,0])
    flat=roll_bicycle(x,u,height=0.)
    torch.testing.assert_close(flat.dx[:2],vp.rhs('D01',x[:2],u).dx)
    r=roll_bicycle(x,u)
    assert r.dx[3]>0
    torch.testing.assert_close(r.aux['ay']*1500-1200*.48*r.dx[3],r.aux['fy'].sum())
    out=vp.get_model('G05',mu=.5,gravity=10).step(x*0,vec([6,8]),dt=.2)
    assert out.saturated
    torch.testing.assert_close(out.x,vec([.06,.08,.6,.8]))


def test_drive_allocation_and_atomicity():
    t,gap=allocate(900,vec([500,500]),vec([300,0]),1.,radius=.5)
    torch.testing.assert_close(t,vec([200,250]))
    assert gap==0
    assert allocate(200.,vec([0,0]),vec([0,0]),0.)[1]==200
    settings=Settings(delay_steps=0)
    x=pose().repeat(2,1)
    x[1,2]=1.5
    s=initial(x[:,-4:],settings)
    cmd=vec([.01]*4+[0]*4+[300]*4).repeat(2,1)
    out=drive_step(vp.get_model('W04'),x,s,cmd,dt=.001,settings=settings)
    assert out.valid.tolist()==[True,False]
    assert (out.actuator.state.temperature[0]>settings.ambient).all()
    assert out.actuator.heat[1].sum()==0
    torch.testing.assert_close(out.actuator.state.temperature[1],s.temperature[1])


def test_discrete_fleet_and_friction():
    m=vp.get_model('A05',vehicle=fleet('farm'),wheel=WheelGroup(.5,60,10000))
    x=vec([0,0,0,5,0,0,10,10,10,10])
    assert m.step(x,x.new_zeros(8),dt=.001).valid
    z=vec([0.,0.,.002])
    v=vec([1.,-1.,0.])
    state,f=lugre(z,v,2.,viscous=0)
    torch.testing.assert_close(f,vec([-3000.,3000.,-200.]),atol=1e-7,rtol=1e-8)
    z1,_=lugre(z,v,.01)
    z2,_=lugre(z1,v,.01)
    torch.testing.assert_close(z2,lugre(z,v,.02)[0])
    assert state[2]==z[2]
    with pytest.raises(KeyError):
        vp.get_model('N07')
