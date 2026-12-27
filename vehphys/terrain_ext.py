"""Synthetic road profiles, local friction fields and tracked vehicle dynamics."""
import math
from dataclasses import dataclass
import torch
from .soil import Soil
from .terrain import Road
from .equations import Rates
from .heavy import _check, integrate
from .components import sample_grid


def roughness(s, density, length, harmonics, seed=0, exponent=2.):
    """One-sided displacement PSD in m^3 at 0.1 cycles/m. Periodic, zero mean."""
    if (not math.isfinite(length) or length<=0 or type(harmonics)!=int or harmonics<1
            or not math.isfinite(exponent) or not s.is_floating_point()):
        raise ValueError('profile domain')
    psd=torch.as_tensor(density,dtype=s.dtype,device=s.device)
    if psd.ndim or not torch.isfinite(psd) or psd<=0:
        raise ValueError('positive spectral density')
    phase=torch.rand(harmonics,generator=torch.Generator().manual_seed(seed),
                     dtype=torch.double).to(s)*2*math.pi
    f=torch.arange(1,harmonics+1,dtype=s.dtype,device=s.device)/length
    amp=(2*psd*(f/.1).pow(-exponent)/length).sqrt()
    return (amp*torch.cos(2*math.pi*s[...,None]*f+phase)).sum(-1)


def test_road(reference,kind,*,slope=0.,bank=0.,amplitude=1.,seed=15):
    """Finite fields in metres. Illustrative coefficients only."""
    axis=torch.arange(-16,48.01,.25,dtype=reference.dtype,device=reference.device)
    y,x=torch.meshgrid(axis[:129],axis,indexing='ij')
    h=slope*x+bank*y
    dry=torch.full_like(x,.85)
    wet=torch.full_like(x,.38)
    water=torch.zeros_like(x)
    if kind=='paving':
        h=h+amplitude*roughness(axis,16e-6,64.,96,seed)
    elif kind=='port':
        h=h-.012*amplitude*torch.exp(-((x-6)/.32)**2)
        water=torch.sigmoid(4*(x-2))*torch.sigmoid(6*y)
    elif kind=='haul':
        h=h+amplitude*(.018*torch.sin(x*math.pi)-.035*torch.exp(-((y.abs()-2.5)/.55)**2))
        dry=torch.full_like(x,.55)
        wet=torch.full_like(x,.29)
        water=.5+.45*torch.sin(x/4)
    elif kind=='ice':
        dry=.65-.54*torch.sigmoid(5*(x-3))*torch.sigmoid(5*y)
        wet=dry
    elif kind=='thaw':
        h=h-amplitude*.08*torch.exp(-((x-7)/3)**2-(y/2)**2)
        dry=torch.full_like(x,.44)
    elif kind=='rock':
        h=h+amplitude*.045*torch.exp(-((x-4)/.55)**2-((y-1)/.6)**2)
    elif kind!='plane':
        raise ValueError('unknown surface')
    return Road(h,dry,wet,water,(-16.,-16.),.25)


def crosswind(x,wind_world,area=8.,coefficient=.9,rho=1.225,arm=.5):
    """Prescribed side area, lateral drag only. Output [Fx,Fy,Mz] at CG."""
    if (min(area,coefficient,rho)<0 or not all(map(math.isfinite,(area,coefficient,rho,arm)))
            or x.shape[-1]!=6 or wind_world.shape[-1]!=2):
        raise ValueError('wind parameters')
    psi=x[...,2]
    rel=-wind_world[...,0]*psi.sin()+wind_world[...,1]*psi.cos()-x[...,4]-x[...,5]*arm
    lateral=.5*rho*area*coefficient*rel*rel.abs()
    return torch.stack([torch.zeros_like(lateral),lateral,lateral*arm],-1)


@dataclass(frozen=True)
class Tracks:
    mass:float=12000.
    inertia:float=25000.
    length:float=3.
    width:float=.55
    gauge:float=2.2
    gravity:float=9.81
    segments:int=24

    def __post_init__(self):
        if (type(self.segments)!=int or self.segments<2 or self.gauge<=self.width
                or any(not math.isfinite(i) or i<=0 for i in vars(self).values())):
            raise ValueError('track parameters')


def tracked(x,u,*,vehicle=Tracks(),soil=Soil(),road=None,history=None):
    """Two continuous tracks, prescribed forward belt speeds and virgin soil.
    State [X,Y,yaw,vx,vy,r]. Each track integrates longitudinal and lateral shear.
    """
    x,u,ok=_check(x,u,6,2)
    p=vehicle
    X,Y,psi,v,w,r=x.unbind(-1)
    ok=ok&(u>.1).all(-1)&(v>.1)
    c,s=psi.cos(),psi.sin()
    a=(torch.arange(p.segments,dtype=x.dtype,device=x.device)+.5)/p.segments
    dx=p.length*(.5-a)
    dy=x.new_tensor([p.gauge/2,-p.gauge/2])[:,None]
    gx,gy=0*v,0*v
    if road is not None:
        sites=torch.stack([X[...,None,None]+c[...,None,None]*dx-s[...,None,None]*dy,
                           Y[...,None,None]+s[...,None,None]*dx+c[...,None,None]*dy],-1)
        z,_,inside=road.sample(sites)
        ok=ok&inside.all((-1,-2))
        gx=(z*dx).sum((-1,-2))/(2*dx.square().sum())
        gy=(z[...,0,:]-z[...,1,:]).mean(-1)/p.gauge
    gn=p.gravity/torch.sqrt(1+gx.square()+gy.square())
    pressure=p.mass*gn/(2*p.width*p.length)
    modulus=soil.kc/p.width+soil.kphi
    depth=(pressure/modulus)**(1/soil.exponent)
    compaction=p.width*pressure*depth/(soil.exponent+1)
    resistance=compaction[...,None].expand_as(u)
    if history is not None:
        if road is None or history.shape!=road.height.shape or history.dtype!=x.dtype or history.device!=x.device:
            raise ValueError('rut depth requires a matching road grid')
        # Integrate p(z) dz only above the deepest previous plastic deformation.
        leading=torch.stack([X[...,None]+c[...,None]*p.length/2-s[...,None]*dy[:,0],
                             Y[...,None]+s[...,None]*p.length/2+c[...,None]*dy[:,0]],-1)
        old,inside=sample_grid(history,leading,road.origin,road.spacing)
        ok=ok&inside.all(-1)&(old>=0).all(-1)
        fraction=(old.clamp_min(0)/depth[...,None]).clamp_max(1.)
        resistance=resistance*(1-fraction.pow(1+soil.exponent))
    duration=p.length*a/u[...,None].clamp_min(.1)
    sx=v[...,None,None]-r[...,None,None]*dy-u[...,None]
    sy=w[...,None,None]+r[...,None,None]*dx
    jx=sx*duration
    jy=sy*duration
    length=torch.linalg.vector_norm(torch.stack([jx,jy],-1),dim=-1)
    ratio=torch.where(length>0,-torch.expm1(-length/soil.shear_length)/torch.where(
        length>0,length,1.),1/soil.shear_length)
    limit=soil.cohesion+pressure*math.tan(soil.phi)
    gain=-limit[...,None,None]*ratio*(p.width*p.length/p.segments)
    fx,fy=gain*jx,gain*jy
    ax=(fx.sum((-1,-2))-resistance.sum(-1))/p.mass
    ay=fy.sum((-1,-2))/p.mass
    moment=(dx*fy-dy*fx).sum((-1,-2))+(dy[:,0]*resistance).sum(-1)
    deriv=torch.stack([c*v-s*w,s*v+c*w,r,ax+r*w-gn*gx,ay-r*v-gn*gy,moment/p.inertia],-1)
    ok=ok&(depth<min(p.width,p.length))&torch.isfinite(deriv).all(-1)
    return Rates(deriv,ok,dict(sinkage=depth,pressure=pressure,compaction=compaction,
        resistance=resistance,thrust=fx.sum(-1),lateral=fy.sum(-1),slip_power=(fx*sx+fy*sy).sum((-1,-2))))


def rut_step(x,u,road,history,*,vehicle=Tracks(),soil=Soil(),dt=.02):
    """One vehicle, perfectly plastic compaction. A failed step commits nothing.

    Grid entries store peak depth below the original terrain. The height gradient
    uses the original terrain, so this models compaction work but not rut guidance.
    """
    if x.shape!=(6,) or not torch.isfinite(history).all() or (history<0).any():
        raise ValueError('one state and a finite nonnegative depth field required')
    p=vehicle
    options=dict(vehicle=p,soil=soil,road=road,history=history)
    out=integrate(tracked,x,u,dt=dt,steps=2,**options)
    if not out.valid:
        return out,history.clone()
    displacement=torch.linalg.vector_norm(out.x[:2]-x[:2])
    sweep=displacement+(out.x[2]-x[2]).abs()*math.hypot(p.length,p.width+p.gauge)/2
    if sweep>min(p.width/2,road.spacing):
        raise ValueError('reduce step to resolve the moving footprint')
    rows,cols=history.shape
    yy,xx=torch.meshgrid(torch.arange(rows,device=x.device,dtype=x.dtype),
                         torch.arange(cols,device=x.device,dtype=x.dtype),indexing='ij')
    state=out.x
    dx=xx*road.spacing+road.origin[0]-state[0]
    dy=yy*road.spacing+road.origin[1]-state[1]
    c,s=state[2].cos(),state[2].sin()
    contact=((dx*c+dy*s).abs()<=p.length/2)&(((dy*c-dx*s).abs()-p.gauge/2).abs()<=p.width/2)
    z=tracked(state,u,**options).aux['sinkage']
    return out,torch.where(contact,torch.maximum(history,z),history)
