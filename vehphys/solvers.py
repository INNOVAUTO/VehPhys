import math
import torch
from .equations import Params, Transition, rhs

def step(name, x, u, p=Params(), *, dt=0.01, substeps=None, mu=1.0, tire="linear", reverse=False, road=None):
    """ZOH RK4. Reject the entire interval when any RK stage is invalid."""
    spin = name in ("L02", "D05", "W02")
    if road is not None and name not in ("W01", "W02"):
        raise ValueError("road sampling requires four separate contacts")
    if substeps is None:
        substeps = max(1, math.ceil(dt / 0.001)) if spin and math.isfinite(dt) else 4
    if not isinstance(substeps, int) or substeps < 1 or not math.isfinite(dt) or dt <= 0:
        raise ValueError("positive dt and integer substeps required")
    h = dt / substeps
    start = x
    valid = torch.ones_like(x[..., 0], dtype=torch.bool)
    saturated = ~valid

    def rate(y):
        nonlocal valid, saturated
        if road is None:
            out = rhs(name, y, u, p, mu=mu, tire=tire, reverse=reverse)
        else:
            from .terrain import road_rhs
            out = road_rhs(road, name, y, u, p, mu=mu, tire=tire, reverse=reverse)
        valid = valid & out.valid & torch.isfinite(out.dx).all(-1)
        if spin:
            # Reject coarse explicit steps relative to the unsaturated wheel mode.
            # The factor 2 is a heuristic margin, not a full stability proof.
            min_v = out.aux["vlong"].abs().amin(dim=-1)
            valid = valid & (h * p.cx * p.radius**2 < 2 * p.inertia * min_v)
        if "saturated" in out.aux:
            saturated = saturated | out.aux["saturated"]
        return torch.where(valid[..., None], out.dx, 0.0)

    for _ in range(substeps):
        k1 = rate(x)
        k2 = rate(x + 0.5 * h * k1)
        k3 = rate(x + 0.5 * h * k2)
        k4 = rate(x + h * k3)
        x = x + (h / 6) * (k1 + 2 * k2 + 2 * k3 + k4)
    rate(x)
    return Transition(torch.where(valid[..., None], x, start), valid, saturated)


def rollout(name, x, controls, p=Params(), *, mu_history=None, **opts):
    """Return states [T+1,...,nx], absorbing validity and activity [T,...]."""
    if len(controls) == 0 or (mu_history is not None and len(mu_history) != len(controls)):
        raise ValueError("check rollout horizon")
    states, mask, active = [x], [], []
    alive = torch.ones_like(x[..., 0], dtype=torch.bool)
    for t, u in enumerate(controls):
        if mu_history is not None:
            opts["mu"] = mu_history[t]
        out = step(name, x, u, p, **opts)
        alive = alive & out.valid
        x = torch.where(alive[..., None], out.x, x)
        states.append(x)
        mask.append(alive)
        active.append(alive & out.saturated)
    return Transition(*map(torch.stack, (states, mask, active)))


def linearize(name, x, u, p=Params(), **opts):
    """Discrete local Jacobians A,B for a single valid sample, away from switches."""
    if x.ndim != 1 or not bool(step(name, x, u, p, **opts).valid):
        raise ValueError("linearize one valid state")
    return torch.func.jacrev(lambda a, b: step(name, a, b, p, **opts).x, argnums=(0, 1))(x, u)
