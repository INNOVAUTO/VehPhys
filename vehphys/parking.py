"""Reduced steering models for low-speed maneuvering."""
import math
import torch
from .equations import Rates, Params, Transition
from .heavy import _check


def implicit_lateral(x,u,p=Params(),*,dt=.02):
    """Coupled backward Euler for D01. Forward speed is an input, including zero."""
    if not math.isfinite(dt) or dt<=0:
        raise ValueError('positive interval')
    x,u,valid=_check(x,u,2,2)
    d,U=u.unbind(-1)
    valid=valid&(U>=0)&(d.abs()<=p.delta_max)
    U=U.clamp_min(0)
    # Multiply by U before discretizing, retaining the regular limit as U tends to zero.
    h=p.a*p.cf-p.b*p.cr
    aa=U*p.m+dt*(p.cf+p.cr)
    ab=dt*(h+p.m*U.square())
    ba=dt*h
    bb=U*p.iz+dt*(p.a**2*p.cf+p.b**2*p.cr)
    det=aa*bb-ab*ba
    valid=valid&(det>0)
    safe=torch.where(valid,det,1.)
    f=U*(p.m*x[...,0]+dt*p.cf*d)
    g=U*(p.iz*x[...,1]+dt*p.a*p.cf*d)
    y=torch.stack([(bb*f-ab*g)/safe,(aa*g-ba*f)/safe],-1)
    valid=valid&torch.isfinite(y).all(-1)
    return Transition(torch.where(valid[...,None],y,x),valid,torch.zeros_like(valid))


def ackermann(delta,wheelbase=2.8,track=1.6):
    """Equivalent center steer to left and right front angles, radians."""
    if (not delta.is_floating_point() or min(wheelbase,track)<=0 or
            not all(map(math.isfinite,(wheelbase,track))) or not torch.isfinite(delta).all()
            or (delta.abs()>=math.pi/2).any()):
        raise ValueError('steering domain')
    t=delta.tan()
    if (t.abs()*track>=2*wheelbase).any():
        raise ValueError('inside wheel would reverse')
    return torch.atan2(torch.stack([t,t],-1)*wheelbase,
                       torch.stack([wheelbase-track*t/2,wheelbase+track*t/2],-1))


def tricycle(x,u,*,wheelbase=2.,track=1.3,radius=.32):
    """One steerable front wheel. Rear axle pose plus FL-equivalent, RL, RR spin angles."""
    if min(wheelbase,track,radius)<=0 or not all(map(math.isfinite,(wheelbase,track,radius))):
        raise ValueError('dimensions')
    x,u,valid=_check(x,u,6,2)
    speed,delta=u.unbind(-1)
    valid=valid&(delta.abs()<1.4)
    delta=torch.where(valid,delta,0.)
    r=speed*delta.tan()/wheelbase
    rates=torch.stack([speed*x[...,2].cos(),speed*x[...,2].sin(),r,
        speed/delta.cos()/radius,(speed-r*track/2)/radius,(speed+r*track/2)/radius],-1)
    return Rates(rates,valid,{})


def skid(x,u,*,left_icr=1.1,right_icr=-1.1,offset=0.):
    """Body-frame longitudinal offset and signed lateral coordinates of track ICRs."""
    if left_icr<=right_icr or not all(map(math.isfinite,(left_icr,right_icr,offset))):
        raise ValueError('ICR locations')
    x,u,ok=_check(x,u,3,2)
    l,r=u.unbind(-1)
    rate=(r-l)/(left_icr-right_icr)
    vx=l+rate*left_icr
    vy=-rate*offset
    c,s=x[...,2].cos(),x[...,2].sin()
    return Rates(torch.stack([vx*c-vy*s,vx*s+vy*c,rate],-1),ok,dict(vx=vx,vy=vy))


def delayed_bicycle(x,queue,u,*,dt=.02,tau=.15,wheelbase=2.8,limit=.65):
    """K03 with first-order steering and an explicit FIFO of commanded angles.
    Supply rear-axle [X,Y,yaw,v,delta], queue [...,delay_steps], [a,delta_set].
    """
    if (min(dt,tau,wheelbase,limit)<=0 or limit>=math.pi/2
        or not all(map(math.isfinite,(dt,tau,wheelbase,limit)))):
        raise ValueError('time or geometry')
    original=x
    x,u,ok=_check(x,u,5,2)
    if queue.shape[:-1]!=x.shape[:-1] or queue.device!=x.device or queue.dtype!=x.dtype:
        raise ValueError('delay queue')
    pending=torch.cat([queue,u[...,1:]],-1)
    ok=ok&torch.isfinite(pending).all(-1)&(x[...,4].abs()<=limit)
    target=torch.where(ok,pending[...,0],0.).clamp(-limit,limit)
    X,Y,yaw,v,delta=x.unbind(-1)
    def angle(t):
        return target+(delta-target)*math.exp(-t/tau)
    # Explicit midpoint for position/yaw and exact zero-order hold for steering.
    ds=dt*(v+.5*dt*u[...,0])
    half=yaw+.5*dt*v*delta.tan()/wheelbase
    result=torch.stack([X+ds*half.cos(),Y+ds*half.sin(),yaw+ds*angle(.5*dt).tan()/wheelbase,
                        v+dt*u[...,0],angle(dt)],-1)
    ok=ok&torch.isfinite(result).all(-1)
    return Transition(torch.where(ok[...,None],result,original),ok,pending[...,0].abs()>limit),torch.where(
        ok[...,None],pending[...,1:],queue)
