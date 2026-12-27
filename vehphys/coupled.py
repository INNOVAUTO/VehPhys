"""Small-angle W02/V04 coupling with unilateral radial springs and force memory."""
import math
from typing import NamedTuple

import torch

from .contact import transient
from .equations import Params, rhs


class Result(NamedTuple):
    planar: torch.Tensor
    ride: torch.Tensor
    force: torch.Tensor
    load: torch.Tensor
    dissipation: torch.Tensor
    limited: torch.Tensor


def advance(planar, ride, force, action, road, *, mu=.8, dt=.0005, height=.5, p=Params()):
    """One partitioned step. See docs/stages/03-tires.md for units and validity."""
    if not (0 < dt <= .001 and math.isfinite(height) and height>=0):
        raise ValueError("positive step up to 1 ms and nonnegative height required")
    if not math.isclose(p.m,4*(p.ms+p.mu_mass)):
        raise ValueError("vertical and planar mass mismatch")
    for t,dims in [(planar,(10,)),(ride,(14,)),(force,(4,2)),(action,(8,)),(road,(4,))]:
        if (t.shape!=(*planar.shape[:-1],*dims) or t.dtype!=planar.dtype or
                t.device!=planar.device or not torch.isfinite(t).all()):
            raise ValueError("invalid coupled state or input")
    delta,torque=action.chunk(2,-1)
    if (delta.abs()>p.delta_max).any():
        raise ValueError("steer outside model domain")
    x,y,psi,u,v,r=planar[...,:6].unbind(-1)
    mu=torch.as_tensor(mu,dtype=planar.dtype,device=planar.device).expand_as(delta)
    if not (torch.isfinite(mu) & (mu>=0)).all():
        raise ValueError("invalid friction")
    front=planar.new_tensor([1.,1.,0.,0.])
    a=front*p.a-(1-front)*p.b
    b=planar.new_tensor([1.,-1.,1.,-1.])*p.track/2
    static=p.m*p.g/(2*(p.a+p.b))*(front*p.b+(1-front)*p.a)
    trial=static+p.kt*(road-ride[...,3:7])
    load=trial.clamp_min(0.)
    c,s=delta.cos(),delta.sin()
    vx=u[...,None]-b*r[...,None]
    vy=v[...,None]+a*r[...,None]
    longitudinal=c*vx+s*vy
    slip=torch.stack((p.radius*planar[...,6:]-longitudinal,s*vx-c*vy),-1)
    # The contact law accepts one scalar stiffness per axis. Group by axle.
    def axle(idx, cy):
        return transient(force[...,idx,:],slip[...,idx,:],(mu*load)[...,idx],
                         longitudinal[...,idx],dt,cx=p.cx,cy=cy,length=.35)
    f=axle(slice(0,2),p.cf/2)
    h=axle(slice(2,4),p.cr/2)
    applied=torch.cat((f.force,h.force),-2)
    fx,fy=applied.unbind(-1)
    bx,by=c*fx-s*fy,s*fx+c*fy
    sx,sy=bx.sum(-1),by.sum(-1)
    rates=torch.stack((u*psi.cos()-v*psi.sin(),u*psi.sin()+v*psi.cos(),r,
                       sx/p.m+r*v,sy/p.m-r*u,(a*by-b*bx).sum(-1)/p.iz),-1)
    spin=(torque-p.radius*fx)/p.inertia
    q=planar+dt*torch.cat((rates,spin),-1)
    base=rhs("V04",ride,road,p).dx[...,7:]
    # Contact at -height gives moments (h Fy, -h Fx, x Fy - y Fx).
    torque_rates=torch.stack((torch.zeros_like(sx),height*sy/p.iroll,-height*sx/p.ipitch),-1)
    correction=torch.cat((torque_rates,(load-trial)/p.mu_mass),-1)
    speed=ride[...,7:]+dt*(base+correction)
    z=torch.cat((ride[...,:7]+dt*speed,speed),-1)
    return Result(q,z,applied,load,torch.cat((f.dissipation,h.dissipation),-1),
                  torch.cat((f.limited,h.limited),-1))
