"""Free rigid body, origin at mass centre. All loads in body coordinates."""
import torch


def cross_matrix(a):
    x,y,z = a.unbind(-1)
    o = torch.zeros_like(x)
    return torch.stack((o,-z,y,z,o,-x,-y,x,o),-1).reshape(*a.shape[:-1],3,3)


def solve_inertia(I, torque):
    """Tensor-only 3x3 LDL^T and triangular solves for symmetric inertia."""
    if I.shape[-2:] != (3,3) or not torch.allclose(I, I.mT):
        raise ValueError("expected symmetric inertia")
    def positive(d):
        if not torch.all(torch.isfinite(d) & (d > 0)):
            raise ValueError("inertia must be positive definite")
        return d
    a = positive(I[...,0,0])
    l, m = I[...,1,0]/a, I[...,2,0]/a
    b = positive(I[...,1,1] - l*l*a)
    n = (I[...,2,1] - m*l*a)/b
    c = positive(I[...,2,2] - m*m*a - n*n*b)
    x,y,z = torque.unbind(-1)
    y = y-l*x
    z = (z-m*x-n*y)/c
    y = y/b-n*z
    x = x/a-l*y-m*z
    return torch.stack((x,y,z),-1)


def body_rhs(R, v, omega, mass, inertia, points, forces, gravity, moment=None):
    """Return world position rate, orientation matrix rate and body velocity rates.

    R transforms body to world. Points and forces [..., contacts, 3].
    Mass is a positive scalar and inertia is the symmetric body inertia.
    """
    if points.shape != forces.shape or forces.shape[-1] != 3:
        raise ValueError("load layout")
    if not (mass > 0):
        raise ValueError("mass")
    H = (inertia @ omega[...,None]).squeeze(-1)
    M = torch.linalg.cross(points,forces).sum(-2)
    if moment is not None:
        M = M + moment
    net = M - torch.linalg.cross(omega,H)
    alpha = solve_inertia(inertia, net)
    dv = forces.sum(-2)/mass + (R.mT @ gravity[...,None]).squeeze(-1)
    return ((R @ v[...,None]).squeeze(-1), R @ cross_matrix(omega),
            dv-torch.linalg.cross(omega,v), alpha)
