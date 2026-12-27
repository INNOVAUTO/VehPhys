"""Tire-aware longitudinal allocation, actuator coupling and a LuGre component."""
import math
from typing import NamedTuple
import torch
from . import actuators


def allocate(total,normal,lateral,friction,radius=.32):
    """Minimize peak longitudinal utilization for aligned wheels. Force in N."""
    if (normal.ndim<1 or normal.shape[-1]==0 or normal.shape!=lateral.shape
            or normal.dtype not in (torch.float32,torch.float64) or normal.dtype!=lateral.dtype
            or normal.device!=lateral.device or not math.isfinite(radius) or radius<=0):
        raise ValueError('expected compatible wheel forces and positive radius')
    mu=torch.as_tensor(friction,dtype=normal.dtype,device=normal.device).expand_as(normal)
    request=torch.as_tensor(total,dtype=normal.dtype,device=normal.device).expand(normal.shape[:-1])
    if not (all(torch.isfinite(t).all() for t in [normal,lateral,request,mu])
            and (mu>=0).all() and (normal>=0).all() and (lateral.abs()<=mu*normal).all()):
        raise ValueError('invalid lateral operating point')
    sq=(mu*normal).square()-lateral.square()
    margin=torch.where(sq>0,torch.sqrt(torch.where(sq>0,sq,1.)),0.)
    capacity=margin.sum(-1)
    scale=(request/torch.where(capacity>0,capacity,1.)).clamp(-1,1)
    fx=margin*scale[...,None]
    return fx*radius,request-fx.sum(-1)


class DriveStep(NamedTuple):
    x: torch.Tensor
    valid: torch.Tensor
    saturated: torch.Tensor
    actuator: actuators.Output


def drive_step(model,x,state,command,*,dt=.01,substeps=None,settings=actuators.Settings()):
    """W02 or W04 with sampled actuators, energy in joules at initial wheel speed."""
    if model.name not in ('W02','W04'):
        raise ValueError('four spinning wheels required')
    control=actuators.update(state,command,x[...,-4:],dt,settings)
    out=model.step(x,control.action,dt=dt,substeps=substeps)
    def commit(new,old):
        mask=out.valid.reshape(out.valid.shape+(1,)*(new.ndim-out.valid.ndim))
        return torch.where(mask,new,old)
    accepted=actuators.State(*(commit(a,b) for a,b in zip(control.state,state)))
    result=actuators.Output(accepted,*(commit(t,torch.zeros_like(t)) for t in control[1:]))
    return DriveStep(out.x,out.valid,out.valid & out.saturated,result)


def lugre(deflection,speed,dt,*,stiffness=100000.,damping=90.,viscous=3.,
          coulomb=3000.,static=3800.,stribeck=.12):
    """Scalar friction contact. Return bristle displacement and opposing end force."""
    if (not all(math.isfinite(k) for k in (dt,stiffness,damping,viscous,coulomb,static,stribeck))
            or min(dt,stiffness,coulomb,stribeck)<=0 or min(damping,viscous)<0 or static<coulomb
            or deflection.shape!=speed.shape or speed.dtype!=deflection.dtype
            or speed.dtype not in (torch.float32,torch.float64) or speed.device!=deflection.device
            or not torch.isfinite(deflection).all() or not torch.isfinite(speed).all()):
        raise ValueError('invalid bristle parameters or inputs')
    limit=coulomb+(static-coulomb)*torch.exp(-(speed/stribeck).square())
    k=speed.abs()*stiffness/limit
    gain=-torch.expm1(-k*dt)/torch.where(k>0,k,1.)
    z=deflection+torch.where(k>0,gain,dt)*(speed-k*deflection)
    return z,-(stiffness*z+damping*(speed-k*z)+viscous*speed)
