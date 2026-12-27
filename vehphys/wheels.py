"""Forward rolling wheel groups with a common effective radius. SI units."""
from dataclasses import dataclass
import math
import torch
from .heavy import _check, multi_axle
from .equations import Rates


@dataclass(frozen=True)
class WheelGroup:
    radius: float
    inertia: float
    stiffness: float

    def __post_init__(self):
        if not all(math.isfinite(v) and v > 0 for v in vars(self).values()):
            raise ValueError("positive radius, inertia and longitudinal slip stiffness required")


def rolling(x, u, *, vehicle, wheel, **environment):
    """State = CG pose, body velocities, wheel speeds. Input = steering, net torques.

    Each axle has left and right groups. A group can represent dual tires.
    Positive torque drives forward. Reject reverse rotation and loss of contact.
    """
    n = 2 * len(vehicle.layout.axles)
    x, u, finite = _check(x, u, 6+n, 2*n)
    steer, torque = u.chunk(2, -1)
    omega = x[..., 6:]
    vx, vy, yaw_rate = x[..., 3:6].split(1, -1)
    dx, dy = x.new_tensor([(a.x-vehicle.cg, sign*a.track/2)
                           for a in vehicle.layout.axles for sign in (1,-1)]).T
    movable = x.new_tensor(vehicle.layout.steer).repeat_interleave(2).bool()
    angle = torch.where(movable, steer, 0.)
    c, s = angle.cos(), angle.sin()
    longitudinal = vx - yaw_rate*dy
    lateral = vy + yaw_rate*dx
    speed = c*longitudinal + s*lateral
    slip = (omega*wheel.radius - speed) / speed.clamp_min(.1)
    command = torch.cat((steer, wheel.stiffness*slip), -1)
    out = multi_axle(x[..., :6], command, vehicle=vehicle, **environment)
    bx, by = out.aux['fx_body'], out.aux['fy_body']
    fx = c*bx + s*by
    acceleration = (torque - wheel.radius*fx) / wheel.inertia
    dxdt = torch.cat((out.dx, acceleration), -1)
    loss = (wheel.radius*omega*fx - longitudinal*bx - lateral*by).sum(-1)
    valid = finite & out.valid & (omega >= 0).all(-1) & torch.isfinite(dxdt).all(-1)
    return Rates(dxdt, valid, dict(out.aux, vlong=speed, slip=slip, fx=fx, contact_loss_W=loss))
