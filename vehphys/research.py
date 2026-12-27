"""Experimental differentiable models. SI, last axis for state variables."""
import torch
from .equations import Params


def yaw_pair(state, steering, speed, stiffness=1., p=Params(), dt=.02):
    """Implicit midpoint update of lateral speed and yaw rate at held speed.

    Returns the dynamic state and the instantaneous small-angle kinematic rate.
    The caller must stay within the linear tire domain.
    """
    if dt <= 0 or state.shape[-1] != 2:
        raise ValueError("expected positive interval and two lateral states")
    if torch.any(speed <= 0) or torch.any(torch.as_tensor(stiffness) <= 0):
        raise ValueError("positive speed and stiffness required")
    cf, cr = p.cf*stiffness, p.cr*stiffness
    h = .5*dt
    t = p.b*cr-p.a*cf
    a = 1+h*(cf+cr)/(p.m*speed)
    b = h*(speed-t/(p.m*speed))
    c = -h*t/(p.iz*speed)
    d = 1+h*(p.a*p.a*cf+p.b*p.b*cr)/(p.iz*speed)
    y,r = state.unbind(-1)
    u = y+h*cf*steering/p.m
    v = r+h*p.a*cf*steering/p.iz
    det = a*d-b*c
    mid = torch.stack(((d*u-b*v)/det,(a*v-c*u)/det),-1)
    return 2*mid-state, speed*steering/(p.a+p.b)


def combine_yaw(dynamic, kinematic, speed, weights):
    """Convex output blend. Parameters are log odds at 15 m/s and slope per 10 m/s."""
    fraction = torch.sigmoid(weights[...,0]+weights[...,1]*(speed-15.)/10.)
    return kinematic+fraction*(dynamic-kinematic)


def shear_stress(displacement, strength, length, peak=0.):
    """Mobilized shear magnitude in Pa, positive displacement in metres."""
    if any(torch.any(torch.as_tensor(a) < 0) for a in (displacement,strength,peak)) or torch.any(torch.as_tensor(length)<=0):
        raise ValueError("nonnegative displacement and stress parameters, positive length required")
    q = displacement/length
    return strength*(-torch.expm1(-q)) + peak*q*torch.exp(1-q)


def contact_thrust(slip, area, contact_length, strength, length, peak=0., cells=32):
    """Straight driven track, uniform normal stress, one side. Midpoint quadrature."""
    if type(cells)!=int or cells<1 or area<=0 or contact_length<=0 or torch.any((slip<0)|(slip>1)):
        raise ValueError("positive footprint, integer cell count and slip in [0,1] required")
    pos = (torch.arange(cells,dtype=slip.dtype,device=slip.device)+.5)/cells
    j = slip[...,None]*contact_length*pos
    return area*shear_stress(j,strength,length,peak).mean(-1)
