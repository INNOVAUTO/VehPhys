"""Additional wheel, terrain and two-wheeler equations with explicit assumptions."""

import torch
from .core import Params, STACK


def whipple(x, u, speed, matrices, g=9.81):
    """B02, q=[lean,steer]. Supply canonical M,C1,K0,K2 in this convention."""
    M, C, K0, K2 = matrices
    q, v = x.chunk(2, -1)
    damping = (C @ v.unsqueeze(-1)).squeeze(-1)
    elastic = ((g * K0 + speed**2 * K2) @ q.unsqueeze(-1)).squeeze(-1)
    acc = torch.linalg.solve(M, (u - speed * damping - elastic).unsqueeze(-1)).squeeze(-1)
    return torch.cat((v, acc), -1)


def dugoff(kappa, alpha, cx, cy, capacity):
    """T04, simple no-speed-dependence convention for kappa > -1, forward rolling."""
    den = (1 + kappa).clamp_min(1e-9)
    fx = cx * kappa / den
    fy = -cy * torch.tan(alpha) / den
    norm = torch.linalg.vector_norm(STACK(fx, fy), dim=-1)
    l = (capacity / (2 * norm.clamp_min(1e-12))).clamp(0, 1)
    valid = (kappa > -1) & (capacity >= 0) & (alpha.abs() < 1.57079632679)
    return STACK(fx, fy) * (l * (2 - l)).unsqueeze(-1), valid


def relax(previous, equilibrium, speed, length, dt):
    """T08 exact constant-input evolution. Zero speed freezes the state."""
    if length <= 0 or dt < 0:
        raise ValueError("invalid relaxation length or interval")
    return previous + (equilibrium - previous) * (-torch.expm1(-speed.abs() * dt / length))


def wheel_sites(x, p=Params()):
    """FL, FR, RL, RR planar positions from CG state, metres."""
    X, Y, yaw = x[..., :3].unbind(-1)
    a = x.new_tensor([1.0, 1.0, 0.0, 0.0]) * p.a - x.new_tensor([0.0, 0.0, 1.0, 1.0]) * p.b
    b = x.new_tensor([1.0, -1.0, 1.0, -1.0]) * (p.track / 2)
    c, s = yaw.cos().unsqueeze(-1), yaw.sin().unsqueeze(-1)
    return STACK(X[..., None] + c * a - s * b, Y[..., None] + s * a + c * b)


def sample_grid(grid, xy, origin, spacing):
    """Scalar field grid[y,x], x/y increasing. Bilinear. Outside -> invalid."""
    if grid.ndim != 2 or min(grid.shape) < 2 or spacing <= 0 or xy.shape[-1] != 2:
        raise ValueError("expected H,W >= 2 and spacing > 0")
    h, w = grid.shape
    col, row = ((xy - xy.new_tensor(origin)) / spacing).unbind(-1)
    valid = (row >= 0) & (row <= h - 1) & (col >= 0) & (col <= w - 1)
    i = row.nan_to_num().floor().long().clamp(0, h - 2)
    j = col.nan_to_num().floor().long().clamp(0, w - 2)
    u, v = (col - j).nan_to_num().clamp(0, 1), (row - i).nan_to_num().clamp(0, 1)
    z = (1 - v) * ((1 - u) * grid[i, j] + u * grid[i, j + 1]) + v * (
        (1 - u) * grid[i + 1, j] + u * grid[i + 1, j + 1]
    )
    valid = valid & torch.isfinite(z)
    return torch.where(valid, z, 0.0), valid


def soil_stress(depth, shear, width, kc, kphi, n, cohesion, phi, length):
    """Static Bekker pressure, magnitude of Janosi-Hanamoto shear. Not drawbar pull."""
    if min(width, length, n) <= 0 or min(kc, kphi, cohesion, phi) < 0 or phi >= 1.57079632679:
        raise ValueError("check material data")
    p = (kc / width + kphi) * depth.clamp_min(0).pow(n)
    tau = (cohesion + p * torch.tan(depth.new_tensor(phi))) * (
        -torch.expm1(-shear.abs() / length)
    )
    return p, torch.where(depth > 0, tau, 0.0)
