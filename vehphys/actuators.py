"""Synthetic serial delay, wheel steering servo, constant-efficiency drive and rotor thermal state."""
from dataclasses import dataclass
from typing import NamedTuple
import math
import torch


@dataclass(frozen=True)
class Settings:
    delay_steps: int = 2
    steer_tau: float = .06
    steer_rate: float = 1.2
    steer_limit: float = .6
    torque_limit: float = 900.
    brake_limit: float = 1400.
    regen_limit: float = 100.
    eta_drive: float = .9
    eta_regen: float = .7
    ambient: float = 20.
    fade_start: float = 300.
    fade_end: float = 600.
    min_fraction: float = .4
    capacity: float = 12000.
    cooling: float = 25.

    def __post_init__(self):
        if not isinstance(self.delay_steps,int) or self.delay_steps<0:
            raise ValueError("integer delay required")
        if not all(math.isfinite(v) for v in vars(self).values()):
            raise ValueError("nonfinite settings")
        if min(self.steer_tau,self.steer_rate,self.steer_limit,self.torque_limit,
               self.brake_limit,self.capacity,self.eta_drive)<=0:
            raise ValueError("positive limits required")
        if not (0<=self.eta_regen<=1 and self.eta_drive<=1 and 0<=self.min_fraction<=1
                and min(self.cooling,self.regen_limit)>=0 and self.fade_start<self.fade_end):
            raise ValueError("invalid thermal or efficiency setting")


class State(NamedTuple):
    pending: torch.Tensor
    delta: torch.Tensor
    temperature: torch.Tensor


class Output(NamedTuple):
    state: State
    action: torch.Tensor
    battery: torch.Tensor
    wheel: torch.Tensor
    loss: torch.Tensor
    heat: torch.Tensor
    cooling: torch.Tensor
    friction: torch.Tensor


def initial(omega, p=Settings()):
    if omega.shape[-1]!=4 or omega.dtype not in (torch.float32,torch.float64):
        raise ValueError("expected four wheel speeds")
    return State(omega.new_zeros((*omega.shape[:-1],p.delay_steps,12)),
                 torch.zeros_like(omega),torch.full_like(omega,p.ambient))


def update(state, command, omega, dt, p=Settings()):
    """Command [...,12] = target angles, signed drive torques, positive brake demands.

    Returns W02 action, signed battery draw, wheel work, powertrain loss,
    friction heat, cooling energy (all per wheel in J), friction magnitudes (Nm).
    """
    if not 0<dt or not math.isfinite(dt):
        raise ValueError("invalid control interval")
    if omega.ndim==0 or omega.shape[-1]!=4 or omega.dtype not in (torch.float32,torch.float64):
        raise ValueError("expected four floating speeds")
    for v,d in [(state.pending,(p.delay_steps,12)),(state.delta,(4,)),(state.temperature,(4,)),
                (command,(12,)),(omega,(4,))]:
        if (v.shape!=(*omega.shape[:-1],*d) or v.device!=omega.device or v.dtype!=omega.dtype
                or not torch.isfinite(v).all()):
            raise ValueError("invalid actuator input")
    if (command[...,8:]<0).any():
        raise ValueError("brake demand must be nonnegative")
    queue=torch.cat((state.pending,command.unsqueeze(-2)),dim=-2)
    target,drive,brake=queue[...,0,:].chunk(3,-1)
    change=(target.clamp(-p.steer_limit,p.steer_limit)-state.delta)*(-math.expm1(-dt/p.steer_tau))
    delta=state.delta+change.clamp(-dt*p.steer_rate,dt*p.steer_rate)
    # Braking takes priority. Drive opposing rotation is cut until speed is zero.
    drive=torch.where((brake>0)|(drive*omega<0),0.,drive.clamp(-p.torque_limit,p.torque_limit))
    regen=brake.clamp_max(p.regen_limit)
    fade=((state.temperature-p.fade_start)/(p.fade_end-p.fade_start)).clamp(0,1)
    limit=p.brake_limit*(1-(1-p.min_fraction)*fade)
    friction=torch.minimum(brake-regen,limit)*omega.sign().abs()
    torque=drive-omega.sign()*(regen+friction)
    work=torque*omega*dt
    prop=drive*omega*dt
    recovered=regen*omega.abs()*dt
    battery=prop/p.eta_drive-p.eta_regen*recovered
    loss=prop*(1/p.eta_drive-1)+recovered*(1-p.eta_regen)
    heat=friction*omega.abs()*dt
    # Backward Euler convection at end temperature.
    t=(state.temperature+heat/p.capacity+dt*p.cooling/p.capacity*p.ambient)/(1+dt*p.cooling/p.capacity)
    cool=dt*p.cooling*(t-p.ambient)
    return Output(State(queue[...,1:,:],delta,t),torch.cat((delta,torque),-1),
                  battery,work,loss,heat,cool,friction)
