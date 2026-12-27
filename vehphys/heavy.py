"""Optional planar vehicle models. SI, left positive, angles in radians."""
from dataclasses import dataclass
import math
import torch
from .equations import Rates, Transition, project
from .special import Layout, mine, port, tractor, rocker


def _check(x, u, n, m):
    if (x.ndim<1 or x.shape[-1]!=n or u.shape!=(*x.shape[:-1],m)
            or x.dtype not in (torch.float32,torch.float64)
            or x.device!=u.device or x.dtype!=u.dtype):
        raise ValueError("state and command layout")
    valid=torch.isfinite(x).all(-1)&torch.isfinite(u).all(-1)
    return torch.where(valid[...,None],x,0.),torch.where(valid[...,None],u,0.),valid


def integrate(model,x,u,dt=.02,steps=4,**kwargs):
    """Zero order hold, classical RK4 and per-sample rollback on rejection."""
    if type(steps)!=int or steps<1 or not math.isfinite(dt) or dt<=0:
        raise ValueError("integration interval")
    start=x
    valid=torch.ones_like(x[...,0],dtype=torch.bool)
    active=~valid
    def rate(z):
        nonlocal valid,active
        out=model(z,u,**kwargs)
        valid=valid & out.valid & torch.isfinite(out.dx).all(-1)
        active=active | out.aux.get('saturated',False)
        return torch.where(valid[...,None],out.dx,0.)
    h=dt/steps
    for _ in range(steps):
        a=rate(x)
        b=rate(x+.5*h*a)
        c=rate(x+.5*h*b)
        d=rate(x+h*c)
        x=x+h*(a+2*b+2*c+d)/6
    rate(x)
    return Transition(torch.where(valid[...,None],x,start),valid,active)


@dataclass(frozen=True)
class FleetVehicle:
    layout: Layout
    mass: float
    inertia: float
    cg: float
    height: float
    gravity: float = 9.81
    cornering_per_load: float = 10.

    def __post_init__(self):
        vals=(self.mass,self.inertia,self.gravity,self.cornering_per_load)
        xx=[a.x for a in self.layout.axles]
        if (min(vals)<=0 or not all(map(math.isfinite,(*vals,self.height,self.cg))) or
                self.height<0 or not min(xx)<self.cg<max(xx)):
            raise ValueError('fleet parameters')


def fleet(name,load=0.):
    """Illustrative mass, inertia and stiffness, no OEM calibration."""
    if not 0<=load<=1 or (name!='mine' and load!=0):
        raise ValueError('payload fraction only for mine')
    if name=='mine':
        m=260690+load*363000
        front=(1-load)*.472*260690+load*.333*623690
        return FleetVehicle(mine(),m,m*19,7*front/m,2.7+load*.8)
    if name=='port':
        return FleetVehicle(port(),55000.,395000.,0.,1.35)
    if name=='farm':
        return FleetVehicle(tractor(),6500.,11200.,1.15,1.05)
    if name in ('earth','moon','mars'):
        return FleetVehicle(rocker(),850.,680.,0.,.65,{'earth':9.81,'moon':1.62,'mars':3.71}[name])
    raise ValueError('unknown fleet vehicle')


def multi_axle(x,u,*,vehicle,road=None,mu=1.,wind=None,equalizer=False):
    """CG [X,Y,yaw,vx,vy,r]. Inputs: all module steer angles then longitudinal N.
    Modules ordered L,R per axle. Symmetric spring-supported deck, small grades.
    A dual pair shares one steering angle and one force request per side.
    """
    p=vehicle
    sides=[(a.x-p.cg,s*a.track/2,a.stiffness_per_side,m)
           for a,m in zip(p.layout.axles,p.layout.steer) for s in (1,-1)]
    n=len(sides)
    x,u,ok=_check(x,u,6,2*n)
    X,Y,yaw,v,w,r=x.unbind(-1)
    dx,dy,k,movable=x.new_tensor(sides).T
    d,request=u.chunk(2,-1)
    ok=ok&((d.abs()<=p.layout.limit)&((movable>0)|(d==0))).all(-1)
    # Fixed axles expose no steering degree of freedom. Keep the invalid-input
    # check above, and suppress spurious sensitivities in the padded command.
    d=torch.where(movable>0,d,0.)
    c,s=yaw.cos(),yaw.sin()
    sites=torch.stack([X[...,None]+c[...,None]*dx-s[...,None]*dy,
                       Y[...,None]+s[...,None]*dx+c[...,None]*dy],-1)
    height=torch.zeros_like(d)
    friction=torch.as_tensor(mu,device=x.device,dtype=x.dtype).expand_as(d)
    if road is not None:
        height,local,inside=road.sample(sites)
        friction=friction*local
        ok=ok&inside.all(-1)
    ok=ok&(torch.isfinite(friction)&(friction>=0)).all(-1)
    friction=torch.where(ok[...,None],friction,0.)
    # K-weighted plane fit. Bilateral symmetry makes the centered columns orthogonal.
    xc=(dx*k).sum()/k.sum()
    l=dx-xc
    xx=(k*l*l).sum()
    yy=(k*dy*dy).sum()
    gx=(height*k*l).sum(-1)/xx
    gy=(height*k*dy).sum(-1)/yy
    residual=height-(height*k).sum(-1,keepdim=True)/k.sum()-gx[...,None]*l-gy[...,None]*dy
    if equalizer:
        if p.layout!=rocker() or p.cg!=0.:
            raise ValueError('equalizer only for the symmetric rover')
        # Small-angle ideal linkage, fixed horizontal spans. Each side has an
        # equal-arm middle/rear bogie. The rocker pivot is at the CG station.
        front,middle,rear=height.reshape(*x.shape[:-1],3,2).unbind(-2)
        bogie=(middle+rear)/2
        bogie_sin=middle-rear
        rocker_sin=(front-bogie)/1.5
        ok=ok&(bogie_sin.abs()<=.2).all(-1)&(rocker_sin.abs()<=.2).all(-1)
        gx=rocker_sin.mean(-1)
        pivots=(front+2*bogie)/3
        gy=(pivots[...,0]-pivots[...,1])/1.8
    gn=p.gravity/torch.sqrt(1+gx*gx+gy*gy)
    weight=p.mass*gn
    longitudinal=v[...,None]-r[...,None]*dy
    lateral=w[...,None]+r[...,None]*dx
    co,si=d.cos(),d.sin()
    speed=co*longitudinal+si*lateral
    alpha=torch.atan2(co*lateral-si*longitudinal,speed.clamp_min(.1))
    ok=ok&(speed>.1).all(-1)
    def loads(ax,ay):
        mx=-p.mass*p.height*ax-xc*weight
        my=-p.mass*p.height*ay
        if equalizer:
            side_load=torch.stack([weight/2+my/1.8,weight/2-my/1.8],-1)
            fraction=(mx/weight+.5)/1.5
            leading=side_load*fraction[...,None]
            pair=(side_load-leading)/2
            return torch.cat([leading,pair,pair],-1)
        return k*(residual+weight[...,None]/k.sum()+mx[...,None]*l/xx+my[...,None]*dy/yy)
    def forces(fz):
        load=fz.clamp_min(0)
        fx,fy,active=project(request,-p.cornering_per_load*load*alpha,friction*load)
        return co*fx-si*fy,si*fx+co*fy,active.any(-1)
    # Iterate the algebraic load transfer equations. Never silently extrapolate lift.
    fz=loads(0.*v,0.*v)
    for _ in range(8):
        bx,by,_=forces(fz)
        fz=loads(bx.sum(-1)/p.mass,by.sum(-1)/p.mass)
    bx,by,active=forces(fz)
    ax,ay=bx.sum(-1)/p.mass,by.sum(-1)/p.mass
    error=(loads(ax,ay)-fz).abs().amax(-1)/weight
    ok=ok&(fz>0).all(-1)&(error<1e-5)
    moment=(dx*by-dy*bx).sum(-1)
    if wind is not None:
        # Prescribed body-axis wrench about CG, no aerodynamic coefficient model.
        wx,wy,wz=wind.expand_as(x[...,:3]).unbind(-1)
        ax,ay,moment=ax+wx/p.mass,ay+wy/p.mass,moment+wz
    deriv=torch.stack([c*v-s*w,s*v+c*w,r,ax-gn*gx+r*w,ay-gn*gy-r*v,moment/p.inertia],-1)
    aux=dict(sites=sites,fz=fz,fx_body=bx,fy_body=by,mu=friction,
             slope=torch.stack([gx,gy],-1),residual=error,saturated=active)
    if equalizer:
        aux.update(rocker_angle=rocker_sin.clamp(-1,1).asin(),bogie_angle=bogie_sin.clamp(-1,1).asin())
    return Rates(deriv,ok&torch.isfinite(deriv).all(-1),aux)


@dataclass(frozen=True)
class Joint:
    mass: tuple=(9000.,24000.)
    inertia: tuple=(24000.,260000.)
    # Signed hinge-to-CG and hinge-to-axle distances along each body.
    cg: tuple=(1.5,-4.)
    axle: tuple=(4.,-.4,-7.)
    limit: float=1.25

    def __post_init__(self):
        if (len(self.mass)!=2 or len(self.inertia)!=2 or len(self.cg)!=2 or len(self.axle)!=3
            or min(*self.mass,*self.inertia)<=0
            or not 0<self.limit<math.pi or not all(map(math.isfinite,
                (*self.mass,*self.inertia,*self.cg,*self.axle)))):
            raise ValueError('joint geometry')


def articulated(x,u,*,vehicle=Joint(),mu=.75):
    """Two planar rigid bodies. Hinge XY, yaw1,yaw2, world Vhx,Vhy,r1,r2.
    Input [steer, Fx_front,Fx_drive,Fx_trailer,hinge_torque]. No tire spin.
    """
    x,u,ok=_check(x,u,8,5)
    p=vehicle
    theta=x[...,2:4]
    r=x[...,6:]
    vel=x[...,4:6]
    e=torch.stack([theta.cos(),theta.sin()],-1)
    n=torch.stack([-theta.sin(),theta.cos()],-1)
    d=x.new_tensor(p.cg)
    m=x.new_tensor(p.mass)
    I=x.new_tensor(p.inertia)
    a=x.new_tensor(p.axle)
    # Static vertical reactions and fifth-wheel force from pitch equilibrium.
    if not p.axle[2] or p.axle[0]<=p.axle[1]:
        raise ValueError('degenerate axle locations')
    rear=m[1]*9.81*d[1]/a[2]
    front=(m[0]*9.81*d[0]-(m.sum()*9.81-rear)*a[1])/(a[0]-a[1])
    load=torch.stack([front,m.sum()*9.81-front-rear,rear])
    if (load<0).any():
        raise ValueError('negative static load')
    axis=e[...,[0,0,1],:]
    normal=n[...,[0,0,1],:]
    speed=(vel[...,None,:]*axis).sum(-1)
    side=(vel[...,None,:]*normal).sum(-1)+a*r[...,[0,0,1]]
    delta=torch.stack([u[...,0],0.*u[...,0],0.*u[...,0]],-1)
    c,s=delta.cos(),delta.sin()
    vx=speed*c+side*s
    slip=torch.atan2(side*c-speed*s,vx.clamp_min(.5))
    grip=torch.as_tensor(mu,dtype=x.dtype,device=x.device).expand_as(slip)
    ok=ok&((vx>.5)&(grip>=0)&torch.isfinite(grip)).all(-1)&(delta.abs()<=.65).all(-1)
    gap=theta[...,0]-theta[...,1]
    ok=ok&(gap.abs()<p.limit)
    fx,fy,active=project(u[...,1:4],-9*load*slip,grip*load)
    lateral=fx*s+fy*c
    force=(fx*c-fy*s)[...,None]*axis+lateral[...,None]*normal
    moment=torch.stack([(lateral[...,:2]*a[:2]).sum(-1)+u[...,4],
                         lateral[...,2]*a[2]-u[...,4]],-1)
    # Eliminate angular acceleration to solve a 2x2 SPD system for hinge acceleration.
    H=I+m*d*d
    L=(m*d)[:,None]*n
    rhs=force.sum(-2)+((m*d*r.square())[...,None]*e).sum(-2)-(L*(moment/H)[...,None]).sum(-2)
    lx,ly=L.unbind(-1)
    xx=m.sum()-(lx.square()/H).sum(-1)
    yy=m.sum()-(ly.square()/H).sum(-1)
    xy=-(lx*ly/H).sum(-1)
    bx,by=rhs.unbind(-1)
    acc=torch.stack([yy*bx-xy*by,xx*by-xy*bx],-1)/(xx*yy-xy*xy)[...,None]
    angular=(moment-(L*acc[...,None,:]).sum(-1))/H
    deriv=torch.cat([vel,r,acc,angular],-1)
    return Rates(deriv,ok&torch.isfinite(deriv).all(-1),
                 dict(fz=load,force=force,angle=gap,moment=moment,saturated=active.any(-1)))


def loader(x,u,*,front=1.7,rear=1.8,limit=.75):
    """Articulated steering. Front axle X,Y,yaw, front minus rear yaw.
    Control: signed front axle speed and articulation rate.
    """
    if not (0<limit<math.pi/2 and min(front,rear)>0 and all(map(math.isfinite,(front,rear)))):
        raise ValueError('geometry')
    x,u,ok=_check(x,u,4,2)
    psi,g=x[...,2:].unbind(-1)
    v,dg=u.unbind(-1)
    ok=ok&(g.abs()<=limit)
    q=torch.where(ok,g,0.)
    r=(v*q.sin()+rear*dg)/(rear+front*q.cos())
    vr=v*q.cos()+front*r*q.sin()
    return Rates(torch.stack([v*psi.cos(),v*psi.sin(),r,dg],-1),ok,
                 dict(rear_speed=vr,rear_rate=r-dg))
