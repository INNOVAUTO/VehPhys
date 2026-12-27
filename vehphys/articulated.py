"""Planar no-slip tractor/trailer chains with off-axle hitches."""
from dataclasses import dataclass
import math
import torch


@dataclass(frozen=True)
class Trailer:
    parent_offset: float   # parent axle to hitch, negative means aft
    drawbar: float         # child axle to hitch, forward
    articulation_limit: float = 1.4

    def __post_init__(self):
        if not all(math.isfinite(z) for z in vars(self).values()) or self.drawbar<=0:
            raise ValueError("invalid hitch geometry")
        if not 0<self.articulation_limit<math.pi:
            raise ValueError("invalid articulation limit")


def chain(state, control, trailers, wheelbase=2.8):
    """State [Xr,Yr,tractor yaw,v,steer,parent-child angles...], input [a,steer_rate].

    Return state derivatives, all axle positions, and body headings.
    """
    trailers=tuple(trailers)
    if not math.isfinite(wheelbase) or wheelbase<=0:
        raise ValueError("invalid wheelbase")
    if state.shape[-1]!=5+len(trailers) or control.shape!=(*state.shape[:-1],2):
        raise ValueError("chain layout")
    if (state.dtype not in (torch.float32,torch.float64) or control.dtype!=state.dtype or
        state.device!=control.device or not torch.isfinite(state).all() or not torch.isfinite(control).all()):
        raise ValueError("invalid state or control")
    x,y,yaw,v,delta=state[...,:5].unbind(-1)
    if (delta.abs()>=math.pi/2).any():
        raise ValueError("steering singularity")
    r=v*delta.tan()/wheelbase
    dx=[v*yaw.cos(),v*yaw.sin(),r,*control.unbind(-1)]
    pos=[torch.stack((x,y),-1)]
    angles=[yaw]
    for i,t in enumerate(trailers):
        g=state[...,5+i]
        if (g.abs()>=t.articulation_limit).any():
            raise ValueError("articulation outside domain")
        d=t.parent_offset
        child_yaw=yaw-g
        x=x+d*yaw.cos()-t.drawbar*child_yaw.cos()
        y=y+d*yaw.sin()-t.drawbar*child_yaw.sin()
        pos.append(torch.stack((x,y),-1))
        angles.append(child_yaw)
        child_r=(v*g.sin()+d*r*g.cos())/t.drawbar
        dx.append(r-child_r)
        r,v,yaw=child_r,v*g.cos()-d*r*g.sin(),child_yaw
    return torch.stack(dx,-1),torch.stack(pos,-2),torch.stack(angles,-1)
