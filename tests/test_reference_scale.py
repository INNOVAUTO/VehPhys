"""Regression for the quarter-car vs whole-car scaling in validation.order."""
import numpy as np
from validation.order import oracle


def test_one_corner_is_not_four():
    # A 10 mm body deflection gives 220 N. A 20 mm road input gives 3800 N.
    # Positive active force cancels part of the spring force at both masses.
    out = oracle("V01",np.array([.01,0.,0.,0.]),np.array([.02,20.]))
    np.testing.assert_allclose(out,[0.,0.,-200./335.,4000./40.],rtol=1e-13)


def test_vertical_work_balance():
    # With no body rotation, a uniform relative speed of 1 m/s dissipates
    # c per corner. Static road, zero displacements, no actuator power.
    for name,n,body in (("V01",1,1),("V02",2,2),("V03",2,2),("V04",4,3)):
        z=np.zeros(2*(n+body))
        z[n+body]=1.
        out=oracle(name,z,np.zeros(max(n,2)))
        body_mass=335. if n==1 else 1340.
        power=body_mass*out[n+body]
        assert abs(power+1600*(1 if n==1 else 4))<1e-9
        assert abs(power+sum(out[-n:])*(40 if n==1 else 160/n))<1e-9
