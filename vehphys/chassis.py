"""Force-limited translation, lateral roll dynamics and spatial wheel contact."""
from dataclasses import dataclass
import math
import torch
from .equations import Params, Rates, STACK, project, rhs
from .heavy import _check
from .spatial import body_rhs


def limited_mass(x,u,*,mu=1.,gravity=9.81):
    """G05: inertial velocity and requested acceleration on a level road."""
    if gravity<=0 or not math.isfinite(gravity):
        raise ValueError('positive gravity required')
    x,u,ok=_check(x,u,4,2)
    grip=torch.as_tensor(mu,dtype=x.dtype,device=x.device).expand_as(x[...,0])
    ok=ok & torch.isfinite(grip) & (grip>=0)
    ax,ay,active=project(*u.unbind(-1),torch.where(ok,grip,0.)*gravity)
    return Rates(torch.cat((x[...,2:],STACK(ax,ay)),-1),ok,dict(saturated=active))


def roll_bicycle(x,u,*,p=Params(),sprung=1200.,height=.48,inertia=580.,
                 stiffness=57000.,damping=4800.):
    """D08: lateral velocity at roll axis, yaw rate, body roll, roll rate."""
    if (not all(map(math.isfinite,(sprung,height,inertia,stiffness,damping))) or
            not 0<sprung<=p.m or min(height,damping)<0 or inertia<=0 or stiffness<=sprung*p.g*height):
        raise ValueError('invalid or statically unstable roll parameters')
    x,u,ok=_check(x,u,4,2)
    base=rhs('D01',x[...,:2],u,p)
    phi,rate=x[...,2:].unbind(-1)
    c=sprung*height
    moment=-(stiffness-c*p.g)*phi-damping*rate
    alpha=(moment+c*base.aux['ay'])/(inertia+c*height-c*c/p.m)
    ay=base.aux['ay']+c*alpha/p.m
    dx=STACK(ay-u[...,1]*x[...,1],base.dx[...,1],rate,alpha)
    return Rates(dx,ok & base.valid & (phi.abs()<.25) & torch.isfinite(dx).all(-1),
                 dict(ay=ay,fy=base.aux['fy'],roll_moment=moment))


@dataclass(frozen=True)
class Chassis:
    height: float=.55
    ixx: float=640.
    iyy: float=2200.
    stiffness: float=38000.
    damping: float=3100.
    travel: float=.095

    def __post_init__(self):
        if not all(math.isfinite(v) and v>0 for v in vars(self).values()):
            raise ValueError('positive finite chassis parameters required')


def road_normal(road,xy):
    """Upward normal of the same bilinear patch used by Road.sample."""
    z=road.height
    h,w=z.shape
    col,row=((xy-xy.new_tensor(road.origin))/road.spacing).unbind(-1)
    i=row.floor().long().clamp(0,h-2)
    j=col.floor().long().clamp(0,w-2)
    a,b=(col-j).clamp(0,1),(row-i).clamp(0,1)
    gx=torch.lerp(z[i,j+1]-z[i,j],z[i+1,j+1]-z[i+1,j],b)/road.spacing
    gy=torch.lerp(z[i+1,j]-z[i,j],z[i+1,j+1]-z[i,j+1],a)/road.spacing
    return torch.nn.functional.normalize(STACK(-gx,-gy,torch.ones_like(gx)),dim=-1)


def spatial_car(x,u,*,p=Params(),chassis=Chassis(),road=None,mu=1.):
    """W04: world CG, ZYX attitude stored roll/pitch/yaw, body v, body rates, four spins.

    Massless vertical supports with preload. Reject contact loss and travel limits.
    Wheel torques are signed. Steering and tire forces use FL, FR, RL, RR.
    """
    x,u,valid=_check(x,u,16,8)
    h=chassis.height
    roll,pitch,yaw=x[...,3:6].unbind(-1)
    cr,sr=roll.cos(),roll.sin()
    cp,sp=pitch.cos(),pitch.sin()
    cy,sy=yaw.cos(),yaw.sin()
    R=torch.stack((STACK(cy*cp,cy*sp*sr-sy*cr,cy*sp*cr+sy*sr),
                   STACK(sy*cp,sy*sp*sr+cy*cr,sy*sp*cr-cy*sr),
                   STACK(-sp,cp*sr,cp*cr)),-2)
    v,w,spin=x[...,6:9],x[...,9:12],x[...,12:]
    steer,torque=u.chunk(2,-1)
    def constants(*values):
        return torch.stack([torch.as_tensor(t,dtype=x.dtype,device=x.device) for t in values])
    points=torch.stack([constants(a,b,-h) for a in (p.a,-p.b) for b in (p.track/2,-p.track/2)])
    points=points.expand(*x.shape[:-1],4,3)
    sites=x[...,None,:3]+points@R.mT
    vg=(v[...,None,:]+torch.linalg.cross(w[...,None,:],points))@R.mT
    grip=torch.as_tensor(mu,dtype=x.dtype,device=x.device).expand_as(steer)
    normal=torch.zeros_like(sites)
    normal[...,2]=1
    elevation=torch.zeros_like(steer)
    if road is not None:
        xy=sites[...,:2]
        elevation,local,inside=road.sample(xy)
        normal=road_normal(road,xy)
        grip=grip*local
        valid=valid & inside.all(-1)
    displacement=(elevation-sites[...,2])*normal[...,2]
    vn=(vg*normal).sum(-1)
    static=constants(p.b,p.b,p.a,p.a)*(p.m*p.g/(2*(p.a+p.b)))
    fz=static+chassis.stiffness*displacement-chassis.damping*vn
    axis=STACK(steer.cos(),steer.sin(),torch.zeros_like(steer))@R.mT
    forward=torch.nn.functional.normalize(axis-(axis*normal).sum(-1,keepdim=True)*normal,dim=-1)
    left=torch.linalg.cross(normal,forward)
    vx=(vg*forward).sum(-1)
    vy=(vg*left).sum(-1)
    safe=vx.clamp_min(.1)
    kappa=(p.radius*spin-vx)/safe
    lateral=-.5*constants(p.cf,p.cf,p.cr,p.cr)*torch.atan2(vy,safe)
    fx,fy,active=project(p.cx*kappa,lateral,(grip*fz).clamp_min(0))
    forces=(normal*fz[...,None]+forward*fx[...,None]+left*fy[...,None])@R
    I=torch.diag(constants(chassis.ixx,chassis.iyy,p.iz))
    gravity=constants(0.,0.,-p.g)
    dp,_,dv,dw=body_rhs(R,v,w,p.m,I,points,forces,gravity)
    a,b,c=w.unbind(-1)
    dyaw=(b*sr+c*cr)/cp.clamp_min(.2)
    angles=STACK(a+sp*dyaw,b*cr-c*sr,dyaw)
    dx=torch.cat((dp,angles,dv,dw,(torque-p.radius*fx)/p.inertia),-1)
    valid=valid & (pitch.abs()<.5) & (roll.abs()<.5) & torch.isfinite(dx).all(-1)
    valid=valid & ((vx>p.min_speed)&(spin>=0)&(steer.abs()<=p.delta_max)&(fz>0)&
                   (grip>=0)&torch.isfinite(grip)&(displacement.abs()<=chassis.travel)).all(-1)
    return Rates(dx,valid,dict(fz=fz,fx=fx,fy=fy,sites=sites,normal=normal,
                 vlong=vx,compression=displacement,saturated=active.any(-1),
                 dissipation=(fx*(p.radius*spin-vx)-fy*vy+chassis.damping*vn**2).sum(-1)))
