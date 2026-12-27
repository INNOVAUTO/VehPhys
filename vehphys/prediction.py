"""Closed-form planar prediction; signed speed, unwrapped heading."""
import math
import torch


def ctra(state, dt):
    """G04 [..., X,Y,psi,v,a,r] with constant tangential a and yaw rate."""
    if not math.isfinite(dt) or dt < 0 or state.dtype not in (torch.float32, torch.float64):
        raise ValueError("nonnegative finite time and real floating state required")
    X, Y, psi, v, a, r = state.unbind(-1)
    t = r * (dt / 2)
    small = t.abs() < .2
    z = torch.where(small, torch.ones_like(t), t)
    q = torch.where(small, t, torch.zeros_like(t)).square()
    sinc = torch.where(small, 1+q*(-1/6+q*(1/120+q*(-1/5040+q/362880))), z.sin()/z)
    ds = torch.where(small, t*(-1/3+q*(1/30+q*(-1/840+q*(1/45360-q/3991680)))),
                     (z*z.cos()-z.sin())/z.square())
    mid = psi+t
    along = dt*(v+a*dt/2)*sinc
    left = -.5*a*dt**2*ds
    return torch.stack((X+along*mid.cos()-left*mid.sin(),
                        Y+along*mid.sin()+left*mid.cos(),
                        psi+2*t, v+a*dt, a, r), -1)
