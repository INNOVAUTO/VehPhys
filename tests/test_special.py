import math
import pytest
from vehphys.special import (port, mine, tractor, rocker, wheel_commands, mine_load,
                             lean, track_motion, rocker_side, path, footprint)


@pytest.mark.parametrize("vehicle,twist",[(port(),(2.,.3,.24)),(port(),(-2.,-.3,-.24)),
                            (mine(),(3.,0.,.12)),(tractor(),(2.,0.,-.2)),(rocker(),(.3,0.,.1))])
def test_no_slip(vehicle,twist):
    u,v,r=twist
    commands=wheel_commands(vehicle,*twist)
    for j,(a,speed) in enumerate(commands):
        axle=vehicle.axles[j//2]
        y=axle.track/2*(1 if j%2==0 else -1)
        assert abs(speed*math.cos(a)-(u-r*y))<1e-10
        assert abs(speed*math.sin(a)-(v+r*axle.x))<1e-10


def test_static_mine():
    for t,pct in [(0,.472),(1,.333)]:
        f=mine_load(t)
        weight=sum(map(sum,f.values()))
        assert weight==pytest.approx((260690+363000*t)*9.81)
        assert sum(f['F'])/weight==pytest.approx(pct)
    mid=mine_load(.5)
    assert sum(mid["R"])==pytest.approx((sum(mine_load(0)["R"])+sum(mine_load(1)["R"]))/2)
    with pytest.raises(ValueError):
        mine_load(1.01)


def test_faults():
    with pytest.raises(ValueError):
        wheel_commands(mine(),3,.1,0)
    with pytest.raises(ValueError):
        wheel_commands(tractor(),.01,0,.4)
    with pytest.raises(ValueError):
        rocker_side(.5,1.,0.)
    with pytest.raises(ValueError):
        track_motion(1.,1.,0.)
    assert all(a==pytest.approx(math.pi/2) for a,s in wheel_commands(port(),0,1,0))


def test_terrain_surrogates():
    assert lean(6,.05)==pytest.approx(-lean(-6,-.05))
    assert track_motion(1,1,2)==(1,0)
    assert track_motion(-1,1,2)==(0,1)
    assert track_motion(1,1,2,(0,.4))==pytest.approx((.8,-.2))
    out=rocker_side(.2,.05,-.1)
    x,y=out["projected_spans"]
    assert x*x+.15**2==pytest.approx(1.)
    assert y*y+(.2-out['pivot'])**2==pytest.approx(2.25)


def test_swept_bounds():
    vehicle=port()
    coarse,bound=path(vehicle,2.,.2,.1,samples=41)
    fine,half=path(vehicle,2.,.2,.1,samples=81)
    assert bound==pytest.approx(2*half)
    for i in range(1,len(fine),2):
        for a,b in zip(fine[i],coarse[i//2]):
            assert math.dist(a,b)<=bound
    loop,_=path(vehicle,2.,0.,.1,seconds=20*math.pi)
    for a,b in zip(loop[-1],footprint(vehicle.box,(0.,0.,0.))):
        assert math.dist(a,b)<1e-11
