"""State maps on a supplied regular 3-D surface chart. All axes right handed."""
import torch


def polar(x, inverse=False):
    """D03 <-> D04, forward half plane only. Returns state and validity."""
    a, b = x[..., 3:5].unbind(-1)
    ok = torch.isfinite(x).all(-1) & (a > 0)
    if inverse:
        ok = ok & (b.abs() < torch.pi/2)
    a, b = torch.where(ok,a,1.), torch.where(ok,b,0.)
    pair = (a*b.cos(), a*b.sin()) if inverse else (torch.hypot(a,b),torch.atan2(b,a))
    return torch.cat((x[..., :3],torch.stack(pair,-1),x[..., 5:]),-1), ok


def road_frame(tangent_s, tangent_y):
    """Local Darboux basis from two surface derivatives in world coordinates."""
    def unit(t):
        norm = torch.linalg.vector_norm(t,dim=-1,keepdim=True)
        if not torch.all(torch.isfinite(norm) & (norm > 1e-8)):
            raise ValueError("singular chart")
        return t/norm
    e = unit(tangent_s)
    n = unit(torch.linalg.cross(e,unit(tangent_y)))
    return torch.stack((e,torch.linalg.cross(n,e),n),-1)


def surface_pose(origin, ds, dy, height, heading):
    frame = road_frame(ds,dy)
    e, l, n = frame.unbind(-1)
    c, s = heading.cos()[...,None], heading.sin()[...,None]
    return origin+height[...,None]*n, torch.stack((c*e+s*l,c*l-s*e,n),-1)


def chart_rates(ds,dy,v_world):
    """Least-squares chart rates and residual normal speed at surface height zero."""
    n = road_frame(ds,dy)[...,2]
    J = torch.stack((ds,dy),-1)
    q, r = torch.linalg.qr(J,mode="reduced")
    rates = torch.linalg.solve_triangular(r,q.mT @ v_world[...,None],upper=True)
    return rates.squeeze(-1),(n*v_world).sum(-1)


def local_pose(origin, ds, dy, position, forward):
    """Resolve local displacement and tangent heading at a known chart point."""
    basis = road_frame(ds,dy).mT
    f = (basis @ forward[...,None]).squeeze(-1)
    if not torch.all(torch.hypot(f[...,0],f[...,1]) > 1e-8):
        raise ValueError("heading undefined")
    return (basis @ (position-origin)[...,None]).squeeze(-1), torch.atan2(f[...,1],f[...,0])
