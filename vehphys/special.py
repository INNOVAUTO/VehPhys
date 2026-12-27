"""Reduced vehicle examples for low-speed layout and consistency experiments."""
from dataclasses import dataclass
from math import atan2, asin, sin, cos, hypot, isfinite, pi, sqrt
from .loading import Axle, Load, static_loads


@dataclass(frozen=True)
class Layout:
    name: str
    axles: tuple[Axle, ...]
    steer: tuple[bool, ...]
    limit: float
    # Extents relative to the reference point, aft / forward / half-width.
    box: tuple[float, float, float]

    def __post_init__(self):
        if (not self.axles or len(self.axles)!=len(self.steer) or
                len(set(a.name for a in self.axles))!=len(self.axles) or
                not 0 < self.limit <= pi/2 or len(self.box)!=3 or
                not all(isfinite(x) and x>0 for x in self.box)):
            raise ValueError("layout configuration")
        if any(not (-self.box[0]<=a.x<=self.box[1]) or a.track/2>self.box[2] for a in self.axles):
            raise ValueError("wheel centres outside body box")


def port():
    return Layout("port",tuple(Axle(f"A{i+1}",x,2.4,1.2e6,2)
                                for i,x in enumerate((3.75,2.25,.75,-.75,-2.25,-3.75))),
                  (True,)*6,pi/2,(4.6,4.6,1.55))


def mine():
    return Layout("mine",(Axle("F",7.,6.,6e6),Axle("R",0.,5.,9e6,2)),
                  (True,False),.65,(4.,11.,5.))


def tractor():
    return Layout("farm",(Axle("F",2.7,1.8,120000),Axle("R",0.,2.1,180000)),
                  (True,False),.7,(1.,3.5,1.4))


def rocker():
    return Layout("rocker",tuple(Axle(k,x,1.8,20000) for k,x in zip("FMR",(1.,0.,-1.))),
                  (True,False,True),1.1,(1.3,1.3,1.1))


def wheel_commands(layout, vx, vy, rate):
    """Wheel angle and signed rolling speed (left then right per axle).

    A fixed wheel must have zero lateral speed. Angle modulo pi permits reverse.
    """
    if not all(map(isfinite,(vx,vy,rate))):
        raise ValueError("nonfinite twist")
    commands=[]
    for axle, movable in zip(layout.axles,layout.steer):
        for y in (axle.track/2,-axle.track/2):
            u,v=vx-rate*y,vy+rate*axle.x
            if not movable and abs(v)>1e-10:
                raise ValueError("incompatible fixed axle")
            angle=atan2(v,u) if movable and (u or v) else 0.
            if angle>pi/2:
                angle-=pi
            elif angle< -pi/2:
                angle+=pi
            if abs(angle)>layout.limit+1e-12:
                raise ValueError("wheel steer limit")
            commands.append((angle,u*cos(angle)+v*sin(angle)))
    return commands


def mine_load(fraction):
    """Static load pattern inferred from rated endpoint fractions, not validation data."""
    if not 0<=fraction<=1:
        raise ValueError("fraction must lie in [0,1]")
    tare,payload=623690.-363000.,363000.
    x_load=7*(.333*(tare+payload)-.472*tare)/payload
    loads=[Load(tare,7*.472)]
    if fraction:
        loads.append(Load(fraction*payload,x_load))
    return static_loads(mine().axles, loads)


def lean(speed, curvature, gravity=9.81):
    """Ideal two-wheel equilibrium lean into the turn, measured from vertical."""
    if not all(map(isfinite,(speed,curvature,gravity))) or gravity<=0:
        raise ValueError("invalid gravity or motion")
    return atan2(speed*speed*curvature,gravity)


def track_motion(left,right,gauge,slip=(0.,0.)):
    """Effective velocity of each track, no lateral skid law."""
    if (len(slip)!=2 or not all(map(isfinite,(left,right,gauge,*slip))) or
            gauge<=0 or not all(0<=s<=1 for s in slip)):
        raise ValueError("invalid track inputs")
    l,r=left*(1-slip[0]),right*(1-slip[1])
    return (l+r)/2,(r-l)/gauge


def rocker_side(front, middle, rear, bogie_span=1., rocker_span=1.5):
    """One ideal rocker-bogie side, axle heights, symmetric bogie, straight rocker."""
    if (not all(map(isfinite,(front,middle,rear,bogie_span,rocker_span)))
            or min(bogie_span,rocker_span)<=0):
        raise ValueError("link geometry")
    pivot=(middle+rear)/2
    a,b=middle-rear,front-pivot
    if abs(a)>=bogie_span or abs(b)>=rocker_span:
        raise ValueError("vertical or unreachable link")
    spans=(sqrt(bogie_span**2-a*a),sqrt(rocker_span**2-b*b))
    if spans[1]<=spans[0]/2:
        raise ValueError("crossed axles")
    return dict(bogie=asin(a/bogie_span),rocker=asin(b/rocker_span),
                pivot=pivot,projected_spans=spans)


def footprint(box,pose):
    """Closed rectangular outline, (rear overhang, forward reach, half width)."""
    a,b,w=box
    x,y,yaw=pose
    if not all(map(isfinite,(*pose,*box))) or min(box)<=0:
        raise ValueError("invalid rectangle")
    return [(x+i*cos(yaw)-j*sin(yaw),y+i*sin(yaw)+j*cos(yaw))
            for i,j in ((-a,-w),(b,-w),(b,w),(-a,w),(-a,-w))]


def path(layout, vx, vy, rate, seconds=8., samples=81):
    """Sample exact constant twist from identity. Report a bound on missed point travel."""
    wheel_commands(layout,vx,vy,rate)
    if not isfinite(seconds) or seconds<=0 or type(samples)!=int or samples<2:
        raise ValueError("sampling")
    dt=seconds/(samples-1)
    bound=.5*dt*(hypot(vx,vy)+abs(rate)*hypot(max(layout.box[:2]),layout.box[2]))
    outlines=[]
    for i in range(samples):
        t=i*dt
        a=rate*t/2
        scale=t*(sin(a)/a if a else 1.)
        pose=(scale*(vx*cos(a)-vy*sin(a)),scale*(vx*sin(a)+vy*cos(a)),2*a)
        outlines.append(footprint(layout.box,pose))
    return outlines,bound
