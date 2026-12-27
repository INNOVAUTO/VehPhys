"""Differentiable observation and contact laws fitted offline. SI units."""
import torch
from .brake_world import brakes, balance
from .research import yaw_pair


def scheduled_yaw(steering, speed, coefficients):
    """Time-last, 50 Hz, positive measured speed, zero initial lateral state.

    Coefficients map a bank of linear dynamic and kinematic responses to yaw.
    """
    if (steering.shape != speed.shape or steering.ndim<1 or not steering.shape[-1] or
            coefficients.shape!=(24,) or not torch.isfinite(steering).all() or
            not torch.isfinite(coefficients).all() or (steering.abs()>torch.pi/2).any()
            or not torch.all((speed>=5)&(speed<25))):
        raise ValueError('outside the calibration domain')
    state = steering.new_zeros((*steering.shape[:-1],2))
    slow = fast = steering[...,0]
    series=[]
    for theta,v in zip(steering.unbind(-1),speed.unbind(-1)):
        slow=.88*slow+.12*theta
        fast=.55*fast+.45*theta
        u,p,h=theta-.19,(v-15)/10,fast-slow
        phi=torch.stack((u,torch.ones_like(u),p*u,p,h,p*h,u.abs()*u,u.square(),p*p*u,p*p,
                         theta-fast,torch.tanh(6*h)),-1)
        state,_=yaw_pair(state,phi@coefficients[:12],v)
        series.append(state[...,1]+v*(phi@coefficients[12:])/2.8)
    return torch.stack(series,-1)


def generalized_shear(j,strength,length,exponent):
    """Nonnegative displacement magnitude. The tangent at zero may be singular."""
    if not (torch.isfinite(j).all() and (j>=0).all() and strength>0 and length>0 and exponent>0):
        raise ValueError('positive parameters and nonnegative displacement required')
    safe=torch.where(j>0,j/length,1.)
    return torch.where(j>0,-strength*torch.expm1(-safe**exponent),0.)


def capacity_step(x,share,grade,coefficients):
    """Downhill speed and temperature. Coefficients in newtons and N/degC."""
    v,t=x.unbind(-1)
    if (coefficients.shape!=(2,) or not torch.isfinite(coefficients).all()
            or coefficients[1]>=0 or not torch.isfinite(x).all() or (v<=0).any()
            or not torch.all((share>=0)&(share<=1)) or not torch.all((grade>.015)&(grade<.25))):
        raise ValueError('invalid downhill state, action or capacity')
    demand=brakes(v,share,grade)
    capacity=(coefficients[0]+coefficients[1]*(t-400)).clamp(0,65000)
    return balance(x,demand,torch.minimum(demand,capacity))
