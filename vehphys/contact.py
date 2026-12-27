"""Wheel-local, bounded synthetic contact laws. SI units, positive x forward."""
import math
from typing import NamedTuple
import torch


class Contact(NamedTuple):
    force: torch.Tensor
    energy: torch.Tensor
    dissipation: torch.Tensor
    limited: torch.Tensor


def _validate(x, cap):
    if x.shape[-1:] != (2,) or x.dtype not in (torch.float32,torch.float64):
        raise ValueError("expected floating pairs")
    cap = torch.as_tensor(cap,device=x.device,dtype=x.dtype).expand(x.shape[:-1])
    if not torch.isfinite(x).all() or not (torch.isfinite(cap) & (cap>=0)).all():
        raise ValueError("finite demand and nonnegative friction capacity required")
    return cap


def brush(demand, capacity):
    """Integrate parabolic pressure with collinear shear demand [...,2] in N."""
    cap = _validate(demand,capacity)
    d = torch.linalg.vector_norm(demand,dim=-1)
    loaded = cap>0
    t = d/(3*torch.where(loaded,cap,1.))
    s = torch.clamp(t,max=1.)
    gain = torch.where(t<1,1-s+s.square()/3,cap/torch.where(d>0,d,1.))
    return torch.where(loaded[...,None],demand*gain[...,None],0.)


def transient(previous, slip_velocity, capacity, rolling_speed, dt, *,
              cx=100000., cy=40000., length=.35, creep=.05):
    """Backward Euler relaxation and disk projection. See docs/stages/03-tires.md.

    previous is the applied wheel force in the co-rotating contact frame.
    slip_velocity = [R*omega-U, -V]. Positive creep dissipates static preload.
    Return stored energy and discrete dissipated work in joules.
    """
    if not all(math.isfinite(v) and v>0 for v in (cx,cy,length,dt)) or not math.isfinite(creep) or creep<0:
        raise ValueError("invalid contact parameters")
    if (previous.shape!=slip_velocity.shape or previous.device!=slip_velocity.device or
            previous.dtype!=slip_velocity.dtype or not torch.isfinite(slip_velocity).all()):
        raise ValueError("matching wheel velocity and force required")
    cap = _validate(previous,capacity)
    u = torch.as_tensor(rolling_speed,device=previous.device,dtype=previous.dtype).expand(cap.shape)
    if not torch.isfinite(u).all():
        raise ValueError("nonfinite speed")
    k = previous.new_tensor([cx,cy])/length
    decay = (torch.hypot(u,u.new_full((),creep)) if creep else u.abs())/length
    trial = (previous+dt*k*slip_velocity)/(1+dt*decay[...,None])
    norm = torch.linalg.vector_norm(trial,dim=-1)
    limited = norm>cap
    scale = torch.where(limited,cap/torch.where(norm>0,norm,1.),1.)
    force = torch.where((cap>0)[...,None],trial*scale[...,None],0.)
    energy = .5*(force.square()/k).sum(-1)
    initial = .5*(previous.square()/k).sum(-1)
    dissipation = dt*(force*slip_velocity).sum(-1)+initial-energy
    return Contact(force,energy,dissipation,limited)
