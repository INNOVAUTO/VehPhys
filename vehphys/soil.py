"""Per-cell pressure driven, rate-independent soil envelope, SI. No soil transport."""
from dataclasses import dataclass
from typing import NamedTuple
import math
import torch


@dataclass(frozen=True)
class Soil:
    kc: float = 3000.
    kphi: float = 700000.
    width: float = .3
    exponent: float = 1.1
    recovery: float = .2
    cohesion: float = 500.
    phi: float = .45
    shear_length: float = .03

    def __post_init__(self):
        if (not all(map(math.isfinite, vars(self).values())) or
                min(self.kc,self.kphi,self.cohesion)<0 or
                min(self.width,self.exponent,self.shear_length,self.kc+self.kphi)<=0 or
                not 0<=self.recovery<=1 or not 0<=self.phi<math.pi/2):
            raise ValueError("invalid medium")


class History(NamedTuple):
    peak: torch.Tensor
    shear: torch.Tensor

    def fork(self):
        return History(self.peak.clone(),self.shear.clone())


class Response(NamedTuple):
    state: History
    depth: torch.Tensor
    permanent: torch.Tensor
    stress: torch.Tensor


def initial(grid):
    if grid.ndim<2 or grid.dtype not in (torch.float32,torch.float64):
        raise ValueError("floating grid required")
    return History(torch.zeros_like(grid),grid.new_zeros((*grid.shape,2)))


def deform(state, pressure, increment, soil=Soil()):
    """Apply simultaneous cell pressures (Pa) and relative tangential displacement (m).

    A complete field per call. An unloaded cell releases the recoverable fraction
    immediately and resets shear. Previous states are immutable by convention.
    """
    if (pressure.ndim<2 or pressure.dtype not in (torch.float32,torch.float64) or
            state.peak.shape!=pressure.shape or state.shear.shape!=(*pressure.shape,2) or
            increment.shape!=state.shear.shape):
        raise ValueError("mismatched cell geometry")
    for t in (state.peak,state.shear,pressure,increment):
        if t.device!=pressure.device or t.dtype!=pressure.dtype or not torch.isfinite(t).all():
            raise ValueError("invalid tensor")
    if (pressure<0).any() or (state.peak<0).any():
        raise ValueError("negative pressure")
    peak=torch.maximum(pressure,state.peak)
    safe=torch.where(peak>0,peak,1.)
    maximum=torch.where(peak>0,(safe/(soil.kc/soil.width+soil.kphi))**(1/soil.exponent),0.)
    permanent=maximum*(1-soil.recovery)
    depth=permanent+soil.recovery*maximum*(pressure/safe)
    j=torch.where((pressure>0)[...,None],state.shear+increment,0.)
    length=torch.linalg.vector_norm(j,dim=-1)
    mobilized=-torch.expm1(-length/soil.shear_length)
    k=torch.where(length>0,mobilized/torch.where(length>0,length,1.),1/soil.shear_length)
    stress=-((soil.cohesion+pressure*math.tan(soil.phi))*k)[...,None]*j
    return Response(History(peak,j),depth,permanent,stress)


def climate(temperature,ice_fraction,snow_fraction,slip_speed,thaw_depth,*,frozen_mu=.22,
            thaw_mu=.38,snow_mu=.32,transition=1.,speed_scale=1.5):
    """Illustrative bounded lookup surrogate, temperatures Celsius, displacement metres.

    Frozen and thawed friction endpoints, thaw displacement and speed scale must be
    calibrated separately. No bearing capacity or water film physics.
    """
    if (temperature.dtype not in (torch.float32,torch.float64) or
            not all(math.isfinite(v) and v>=0 for v in (frozen_mu,thaw_mu,snow_mu,thaw_depth)) or
            not all(math.isfinite(v) and v>0 for v in (transition,speed_scale))):
        raise ValueError("invalid climate configuration")
    for t in (temperature,ice_fraction,snow_fraction,slip_speed):
        if (t.shape!=temperature.shape or t.dtype!=temperature.dtype or
                t.device!=temperature.device or not torch.isfinite(t).all()):
            raise ValueError("climate grid mismatch")
    if ((ice_fraction<0)|(snow_fraction<0)|(ice_fraction+snow_fraction>1)).any():
        raise ValueError("invalid fractions")
    thaw=torch.sigmoid(temperature/transition)
    ice=(frozen_mu+(thaw_mu-frozen_mu)*thaw)/(1+slip_speed.abs()/speed_scale)
    mu=(1-ice_fraction-snow_fraction)*thaw_mu+ice_fraction*ice+snow_fraction*snow_mu
    return mu,-thaw_depth*thaw
