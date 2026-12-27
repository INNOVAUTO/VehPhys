"""Read-only regular road fields and local four-point grade approximation."""
from dataclasses import dataclass
import math

import torch
from .components import wheel_sites, sample_grid
from .equations import Params, Rates, rhs


@dataclass(frozen=True)
class Road:
    height: torch.Tensor
    dry: torch.Tensor
    wet: torch.Tensor
    wetness: torch.Tensor
    origin: tuple[float,float]
    spacing: float

    def __post_init__(self):
        if (len(self.origin)!=2 or not all(map(math.isfinite,(*self.origin,self.spacing))) or
                self.spacing<=0 or self.height.ndim!=2 or min(self.height.shape)<2 or
                self.height.dtype not in (torch.float32,torch.float64)):
            raise ValueError("invalid field geometry")
        for field in (self.height,self.dry,self.wet,self.wetness):
            if (field.shape!=self.height.shape or field.device!=self.height.device or
                    field.dtype!=self.height.dtype or not torch.isfinite(field).all()):
                raise ValueError("all grids must match and be finite")
        if ((self.dry<0)|(self.wet<0)|(self.wetness<0)|(self.wetness>1)).any():
            raise ValueError("invalid material or wetness")

    def sample(self, xy):
        if xy.dtype!=self.height.dtype or xy.device!=self.height.device or xy.shape[-1]!=2:
            raise ValueError("coordinates and grid must match")
        def get(g):
            return sample_grid(g,xy,self.origin,self.spacing)
        z,ok=get(self.height)
        dry,a=get(self.dry)
        wet,b=get(self.wet)
        eta,c=get(self.wetness)
        return z,torch.lerp(dry,wet,eta),ok&a&b&c


def road_rhs(road, name, x, u, p=Params(), *, mu=1., tire="linear", reverse=False):
    """Sample FL,FR,RL,RR at each stage. mu multiplies the local coefficient."""
    if name not in ("W01","W02"):
        raise ValueError("four wheel model required")
    sites=wheel_sites(x,p)
    z,friction,inside=road.sample(sites)
    fl,fr,rl,rr=z.unbind(-1)
    gx=(fl+fr-rl-rr)/(2*(p.a+p.b))
    gy=(fl+rl-fr-rr)/(2*p.track)
    inv=torch.rsqrt(1+gx.square()+gy.square())
    gain=torch.as_tensor(mu,dtype=x.dtype,device=x.device)
    if gain.ndim and gain.shape[-1] not in (1,4):
        raise ValueError("expected scalar or trailing size 1 or 4")
    gain=gain.expand_as(friction)
    out=rhs(name,x,u,p,mu=gain*friction*inv[...,None],tire=tire,reverse=reverse)
    gravity=-p.g*inv[...,None]*torch.stack((gx,gy),-1)
    dx=torch.cat((out.dx[...,:3],out.dx[...,3:5]+gravity,out.dx[...,5:]),-1)
    aux=dict(out.aux)
    aux.update(sites=sites,height=z,inside=inside,grade=torch.stack((gx,gy),-1),
               gravity_body=gravity,local_mu=friction*gain,fz=aux["fz"]*inv[...,None],
               ax=aux["ax"]+gravity[...,0],ay=aux["ay"]+gravity[...,1])
    valid=out.valid & inside.all(-1) & (gain>=0).all(-1)
    return Rates(dx,valid,aux)
