from vehphys.loading import Axle, Load, static_loads, tire_loads
import pytest


def test_passenger_car():
    axles=(Axle('front',1.2,1.6,22000),Axle('rear',-1.6,1.6,22000))
    f=static_loads(axles,[Load(1500,0)])
    assert sum(f['front'])==pytest.approx(1500*9.81*1.6/2.8)
    assert f['rear'][0]==f['rear'][1]


def test_tandem_payload():
    a=[Axle('front',3,2,150000),Axle('R1',-1,2,210000,2),Axle('R2',-2,2,210000,2)]
    w=[Load(8000,0),Load(6000,-.5,.4)]
    f=static_loads(a,w)
    assert sum(map(sum,f.values()))==pytest.approx(14000*9.81)
    assert sum(ax.x*sum(f[ax.name]) for ax in a)==pytest.approx(-3000*9.81)
    assert sum(l-r for l,r in f.values())==pytest.approx(2400*9.81)
    assert sum(tire_loads(a,w)['R1'][0])==pytest.approx(f['R1'][0])
    for ax in a:
        assert f[ax.name][0]>f[ax.name][1]
    with pytest.raises(ValueError):
        static_loads(a,[Load(10000,0,2)])
    with pytest.raises(ValueError):
        static_loads(a[:1],w)
