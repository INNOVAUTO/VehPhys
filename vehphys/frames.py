"""Planar body-fixed measurements, SI. No heading wrapping."""
from dataclasses import dataclass
import math
import torch


def shift(state, dx, dy):
    """[X,Y,psi,vx,vy,r] at origin -> same quantities at fixed body offset."""
    X, Y, psi, vx, vy, r = state.unbind(-1)
    c, s = psi.cos(), psi.sin()
    return torch.stack((X + dx*c - dy*s, Y + dx*s + dy*c, psi,
                        vx - r*dy, vy + r*dx, r), -1)


@dataclass(frozen=True)
class Body:
    name: str
    parent: str | None
    axles: tuple[float, ...]
    track: float


def validate_tree(bodies):
    """Single rooted tree of wheeled bodies, parent before child."""
    seen = set()
    for b in bodies:
        if not b.name or b.name in seen or (b.parent not in seen if seen else b.parent is not None):
            raise ValueError("body identity or parent")
        if not b.axles or len(set(b.axles)) != len(b.axles) or not b.track > 0:
            raise ValueError("axles or track")
        if not all(math.isfinite(x) for x in (*b.axles, b.track)):
            raise ValueError("nonfinite geometry")
        seen.add(b.name)
    if not seen:
        raise ValueError("empty tree")
    return len(seen)
