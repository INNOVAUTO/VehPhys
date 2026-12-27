"""Batched, differentiable reference equations. SI, body forward/left/up."""

from dataclasses import dataclass, fields
import math
from typing import NamedTuple
import torch
from torch import Tensor

from .registry import LAYOUT

STACK = lambda *args: torch.stack(args, dim=-1)


@dataclass(frozen=True)
class Params:
    # Synthetic demonstrator only. Shared scalars, including differentiable 0-D tensors.
    m: float = 1500.0
    iz: float = 2500.0
    a: float = 1.2
    b: float = 1.6
    cf: float = 80000.0  # N/rad, per axle
    cr: float = 80000.0
    cx: float = 100000.0  # N per unit slip, per wheel
    track: float = 1.6
    radius: float = 0.32
    inertia: float = 1.4
    trailer: float = 8.1
    g: float = 9.81
    min_speed: float = 1.0
    delta_max: float = 0.65
    rate_max: float = 1.2
    drag: float = 0.4  # 0.5*rho*Cd*A
    rolling: float = 0.012
    ms: float = 335.0  # sprung mass per corner for ride models only
    mu_mass: float = 40.0  # unsprung mass per corner
    ks: float = 22000.0
    cs: float = 1600.0
    kt: float = 190000.0
    iroll: float = 620.0
    ipitch: float = 2100.0

    def __post_init__(self):
        for field in fields(self):
            v = getattr(self, field.name)
            if isinstance(v, Tensor):
                if v.ndim or not bool(torch.isfinite(v).all()) or bool((v < 0).any()):
                    raise ValueError(field.name)
                nonzero = bool((v > 0).all())
            else:
                if not math.isfinite(v) or v < 0:
                    raise ValueError(field.name)
                nonzero = v > 0
            if field.name not in ("drag", "rolling", "cs") and not nonzero:
                raise ValueError(field.name)
        if bool(torch.as_tensor(self.delta_max >= math.pi / 2).any()):
            raise ValueError("steering singularity")


class Rates(NamedTuple):
    dx: Tensor
    valid: Tensor
    aux: dict


class Transition(NamedTuple):
    x: Tensor
    valid: Tensor
    saturated: Tensor


def tire_force(alpha, stiffness, capacity, law="linear"):
    """Pure lateral force before combined-slip projection. T01/T03/T05."""
    if law == "linear":
        return -stiffness * alpha
    cap = capacity.clamp_min(1e-9)
    if law == "fiala":
        s = (stiffness * alpha.tan() / (3 * cap)).clamp(-1, 1)
        return -capacity * s * (3 - 3 * s.abs() + s.square())
    if law == "magic":
        # Synthetic shape, D = capacity and B*C*D = stiffness.
        z = stiffness * alpha / (1.3 * cap)
        return -capacity * torch.sin(1.3 * torch.atan(z - 0.4 * (z - z.atan())))
    raise ValueError("unknown lateral tire law")


def project(fx, fy, cap):
    """T02 isotropic circle. Return applied force and active set."""
    norm = torch.linalg.vector_norm(STACK(fx, fy), dim=-1)
    active = norm > cap
    scale = torch.where(active, cap / norm.clamp_min(1e-15), 1.0)
    return fx * scale, fy * scale, active


def offset_velocity(vx, vy, r, dx, dy):
    return vx - r * dy, vy + r * dx


def _ride(name, x, u, p):
    # Local perturbations. Positive pitch about +y lowers the nose.
    if name == "V01":
        zs, zu, vs, vu = x.unbind(-1)
        road, fa = u.unbind(-1)
        fs = p.ks * (zs - zu) + p.cs * (vs - vu) - fa
        return STACK(vs, vu, -fs / p.ms, (fs - p.kt * (zu - road)) / p.mu_mass)
    z = x[..., 0]
    one = torch.ones_like(z)
    n = u.size(-1)
    k = x.size(-1) // 2 - n
    q, v = x.chunk(2, -1)
    # Corner z = heave + y*roll - x*pitch.
    if name == "V04":
        arms = [
            (p.a, p.track / 2),
            (p.a, -p.track / 2),
            (-p.b, p.track / 2),
            (-p.b, -p.track / 2),
        ]
        geom = STACK(*(STACK(one, one * y, -one * a) for a, y in arms))
        inertias = STACK(one * 4 * p.ms, one * p.iroll, one * p.ipitch)
    else:
        pitch = name == "V02"
        offsets = (-p.a, p.b) if pitch else (p.track / 2, -p.track / 2)
        geom = STACK(*(STACK(one, one * h) for h in offsets))
        inertias = STACK(one * 4 * p.ms, one * (p.ipitch if pitch else p.iroll))

    def travel(w):
        return (geom * w[..., :k, None]).sum(-2) - w[..., k:]

    fs = p.ks * travel(q) + p.cs * travel(v)
    body = -(geom * fs.unsqueeze(-2)).sum(-1) * (4 / n) / inertias
    wheel = (fs - p.kt * (q[..., k:] - u)) / p.mu_mass
    return torch.cat((v, body, wheel), dim=-1)


def _planar(name, x, u, p, mu, tire, reverse=False):
    four = name.startswith("W")
    spin = name in ("W02", "D05")
    _, _, psi, vx, vy, r = x[..., :6].unbind(-1)
    if name == "D04":
        vx, vy = vx * vy.cos(), vx * vy.sin()
    c, s = psi.cos(), psi.sin()
    n = 4 if four else 2
    zero = torch.zeros_like(vx)
    a, b = zero + p.a, zero + p.b
    w = zero + p.track / 2
    X = STACK(a, a, -b, -b) if four else STACK(a, -b)
    Y = STACK(w, -w, w, -w) if four else STACK(zero, zero)
    cf, cr = zero + p.cf, zero + p.cr
    ca = STACK(cf, cf, cr, cr) / 2 if four else STACK(cf, cr)
    n0 = p.m * p.g / (a + b)
    fz = STACK(b, b, a, a) * n0[..., None] / 2 if four else STACK(b, a) * n0[..., None]
    delta = u[..., :4] if four else STACK(u[..., 0], zero)
    vxw, vyw = offset_velocity(vx[..., None], vy[..., None], r[..., None], X, Y)
    co, si = delta.cos(), delta.sin()
    vlong = co * vxw + si * vyw
    lat = -si * vxw + co * vyw
    direction = -1 if reverse else 1
    safe = (direction*vlong).clamp_min(p.min_speed)
    alpha = torch.atan2(lat, safe)
    cap = mu * fz
    fy0 = tire_force(alpha, ca, cap, tire)
    requests = u[..., -n:]
    aux = {}
    if spin:
        kappa = (p.radius * x[..., 6:] - vlong) / safe
        aux["kappa"] = kappa
        fx0 = p.cx * (4 / n) * kappa
    else:
        fx0 = requests
    fx, fy, act = project(fx0, fy0, cap)
    bx, by = co * fx - si * fy, si * fx + co * fy
    ax, ay = bx.sum(-1) / p.m, by.sum(-1) / p.m
    dvx, dvy = ax + r * vy, ay - r * vx
    dr = (X * by - Y * bx).sum(-1) / p.iz
    if name == "D04":
        speed = x[..., 3].clamp_min(p.min_speed)
        dvx, dvy = (vx * dvx + vy * dvy) / speed, (vx * dvy - vy * dvx) / speed.square()
    dx = STACK(c * vx - s * vy, s * vx + c * vy, r, dvx, dvy, dr)
    if spin:
        dw = (requests - p.radius * fx) / (p.inertia * (4 / n))
        dx = torch.cat((dx, dw), -1)
    valid = ((direction*vlong > p.min_speed) & (delta.abs() <= p.delta_max)).all(-1) & (direction*vx > p.min_speed)
    if name == "D04":
        valid = valid & (x[..., 3] > p.min_speed) & (x[..., 4].abs() < math.pi / 2)
    aux.update(
        fx=fx,
        fy=fy,
        fz=fz,
        ax=ax,
        ay=ay,
        alpha=alpha,
        vlong=vlong,
        force_request=STACK(fx0, fy0),
        saturated=act.any(-1),
    )
    return Rates(dx, valid, aux)


def rhs(name, x, u, p=Params(), *, mu=1.0, tire="linear", reverse=False):
    if reverse and name not in {"D03","D05","W01","W02"}:
        raise ValueError("explicit reverse mode requires signed planar velocities")
    """Evaluate one state [...,nx] and matching input [...,nu]."""
    sx, su = LAYOUT[name]
    if x.shape[-1] != len(sx.split()) or u.shape != (*x.shape[:-1], len(su.split())):
        raise ValueError(f"{name}: state [{sx}], input [{su}]")
    if (
        x.dtype not in (torch.float32, torch.float64)
        or u.dtype != x.dtype
        or u.device != x.device
    ):
        raise ValueError("matching float32 or float64 tensors required")
    ok = torch.isfinite(x).all(-1) & torch.isfinite(u).all(-1)
    x = torch.where(ok[..., None], x, 0.0)
    u = torch.where(ok[..., None], u, 0.0)
    z = torch.zeros_like(x[..., 0])
    aux = {}
    if name in ("D03", "D04", "D05", "W01", "W02", "L02"):
        n = 4 if name.startswith("W") else (1 if name == "L02" else 2)
        mu = torch.as_tensor(mu, dtype=x.dtype, device=x.device)
        if mu.ndim and mu.size(-1) not in (n, 1):
            raise ValueError(f"mu requires {n} contact(s), or one shared value")
        mu = torch.broadcast_to(mu, (*x.shape[:-1], n))
        admissible = torch.isfinite(mu) & (mu >= 0)
        ok = ok & admissible.all(-1)
        mu = torch.where(admissible, mu, 0.0)
        if name != "L02":
            out = _planar(name, x, u, p, mu, tire, reverse)
            return Rates(out.dx, out.valid & ok, out.aux)

    if name == "G02":
        dx = torch.cat((x[..., 2:], u), -1)
    elif name in ("G03", "G04"):
        psi, v = x[..., 2], x[..., 3]
        acc, r = (u if name == "G03" else x[..., 4:]).unbind(-1)
        dx = STACK(v * psi.cos(), v * psi.sin(), r, acc)
        if name == "G04":
            dx = torch.cat((dx, STACK(z, z)), -1)
    elif name == "B04":
        vl, vr = u.unbind(-1)
        v = (vl + vr) / 2
        dx = STACK(v * x[..., 2].cos(), v * x[..., 2].sin(), (vr - vl) / p.track)
    elif name.startswith("K") or name == "A01":
        psi, v = x[..., 2], x[..., 3]
        L = p.a + p.b
        if name == "K04":
            dx = STACK(
                v * psi.cos(), v * psi.sin(), v * x[..., 5], x[..., 4], u[..., 0], u[..., 1]
            )
            ok = ok & (torch.atan(x[..., 5] * L).abs() <= p.delta_max)
        else:
            d = u[..., 1] if name in ("K01", "K02") else x[..., 4]
            ok = ok & (d.abs() <= p.delta_max)
            k = d.clamp(-p.delta_max, p.delta_max).tan() / L
            if name == "K06":
                dr = x[..., 5]
                ok = ok & (dr.abs() <= p.delta_max) & (u[..., 1:].abs() <= p.rate_max).all(-1)
                tr = dr.clamp(-p.delta_max, p.delta_max).tan()
                r = v * (k - tr / L)
                vy = v * tr + p.b * r
                dx = STACK(
                    v * psi.cos() - vy * psi.sin(),
                    v * psi.sin() + vy * psi.cos(),
                    r,
                    *u.unbind(-1),
                )
            else:
                beta = (p.b * k).atan() if name == "K02" else z
                r = v * beta.cos() * k
                dx = STACK(v * (psi + beta).cos(), v * (psi + beta).sin(), r, u[..., 0])
                if name in ("K03", "A01"):
                    ok = ok & (u[..., 1].abs() <= p.rate_max)
                    dx = torch.cat((dx, u[..., 1:2]), -1)
                if name == "A01":
                    gamma = x[..., 5]
                    ok = ok & (gamma.abs() < math.pi / 2)
                    dx = torch.cat((dx, (r - v * gamma.sin() / p.trailer)[..., None]), -1)
    elif name == "L01":
        vx = x[..., 1]
        force, slope, wind = u.unbind(-1)
        air = vx - wind
        resistance = p.drag * air * air.abs() + p.m * p.g * (
            slope.sin() + p.rolling * slope.cos() * vx.sign()
        )
        dx = STACK(vx, (force - resistance) / p.m)
    elif name == "L02":
        v, w = x.unbind(-1)
        ok = ok & (v > p.min_speed)
        slip = (p.radius * w - v) / v.clamp_min(p.min_speed)
        fx, _, act = project(p.cx * slip, z, mu[..., 0] * p.m * p.g)
        dx = STACK(fx / p.m, (u[..., 0] - p.radius * fx) / p.inertia)
        aux.update(fx=fx, kappa=slip, saturated=act, vlong=v[..., None])
    elif name in ("D01", "D02"):
        d, U = u[..., 0], u[..., 1]
        ok = ok & (U > p.min_speed) & (d.abs() <= p.delta_max)
        speed = U.clamp_min(p.min_speed)
        vy, r = x[..., -2:].unbind(-1)
        ff = p.cf * (d - (vy + p.a * r) / speed)
        fr = -p.cr * (vy - p.b * r) / speed
        ay = (ff + fr) / p.m
        dx = STACK(ay - speed * r, (p.a * ff - p.b * fr) / p.iz)
        aux.update(ay=ay, fy=STACK(ff, fr))
        if name == "D02":
            dx = torch.cat((STACK(vy + speed * x[..., 1], r - speed * u[..., 2]), dx), -1)
    else:
        dx = _ride(name, x, u, p)
    return Rates(dx, ok, aux)


