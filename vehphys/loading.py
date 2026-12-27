"""Rigid deck on symmetric pairs of vertical linear wheel springs, level ground."""
from dataclasses import dataclass
from math import isfinite, fsum


@dataclass(frozen=True)
class Axle:
    name: str
    x: float
    track: float
    stiffness_per_side: float
    tires_per_side: int = 1

    def __post_init__(self):
        if (not self.name or not all(map(isfinite,(self.x,self.track,self.stiffness_per_side)))
                or min(self.track,self.stiffness_per_side)<=0 or
                type(self.tires_per_side) is not int or self.tires_per_side<1):
            raise ValueError("invalid axle")


@dataclass(frozen=True)
class Load:
    mass: float
    x: float
    y: float = 0.

    def __post_init__(self):
        if not all(map(isfinite,(self.mass,self.x,self.y))) or self.mass<=0:
            raise ValueError("invalid load")


def static_loads(axles, loads, gravity=9.81):
    """Per-side N, ordered left then right. Refuse a negative contact reaction."""
    axles, loads = tuple(axles), tuple(loads)
    if not loads or not axles or not isfinite(gravity) or gravity<=0:
        raise ValueError("missing load, axle or gravity")
    if len(set(a.name for a in axles))!=len(axles):
        raise ValueError("duplicate axle identifier")
    sides=[(a.x,sign*a.track/2,a.stiffness_per_side) for a in axles for sign in (1,-1)]
    K=fsum(k for x,y,k in sides)
    origin=fsum(k*x for x,y,k in sides)/K
    J=fsum(k*(x-origin)**2 for x,y,k in sides)
    if J<=K*1e-12:
        raise ValueError("longitudinal support is singular")
    H=fsum(k*y*y for x,y,k in sides)
    heave=gravity*fsum(w.mass for w in loads)/K
    pitch=gravity*fsum(w.mass*(w.x-origin) for w in loads)/J
    roll=gravity*fsum(w.mass*w.y for w in loads)/H
    forces=[k*(heave+pitch*(x-origin)+roll*y) for x,y,k in sides]
    if min(forces)<0:
        raise ValueError("unloaded wheel: unilateral equilibrium required")
    return {a.name:tuple(forces[2*i:2*i+2]) for i,a in enumerate(axles)}


def tire_loads(axles,loads,gravity=9.81):
    """Equal sharing within a dual pair, no road height or pressure mismatch."""
    axles=tuple(axles)
    reactions=static_loads(axles,loads,gravity)
    return {a.name:tuple(tuple(side/a.tires_per_side for _ in range(a.tires_per_side))
                         for side in reactions[a.name]) for a in axles}
