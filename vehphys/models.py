"""A uniform stepping interface for fixed and configurable vehicle layouts."""
import math
from dataclasses import dataclass
from types import MappingProxyType
import torch
from . import solvers
from .registry import LAYOUT
from .equations import Params, Transition, Rates
from .heavy import articulated, loader, integrate, multi_axle, fleet
from .terrain_ext import tracked
from .parking import tricycle, skid, delayed_bicycle, implicit_lateral
from .chassis import limited_mass, roll_bicycle, spatial_car
from .wheels import rolling

_EXTRA={
    'G05':('X Y VX VY','AX AY',limited_mass),
    'D08':('vy r roll roll_rate','delta U',roll_bicycle),
    'W04':('X Y Z roll pitch yaw vx vy vz p q r wFL wFR wRL wRR',LAYOUT['W02'][1],spatial_car),
    'A03':('Xh Yh yaw1 yaw2 VXh VYh r1 r2','steer FxF FxD FxT hinge_torque',articulated),
    'A06':('Xf Yf yaw articulation','speed articulation_rate',loader),
    'B01':('Xr Yr yaw angleF angleRL angleRR','speed steer',tricycle),
    'B05':('X Y yaw','left_speed right_speed',skid),
    'B06':('X Y yaw vx vy r','left_belt right_belt',tracked),
    'D06':('vy r','delta U',None),
    'K07':('Xr Yr yaw v delta','a delta_set',None),
}
MODEL_IDS=tuple(LAYOUT)+tuple(_EXTRA)+('A05',)


@dataclass(frozen=True)
class VehicleModel:
    name: str
    states: tuple
    inputs: tuple
    options: MappingProxyType
    _rate: object

    def step(self,x,u,*,dt=.01,substeps=None):
        if (x.ndim<1 or x.shape[-1]!=len(self.states) or u.shape!=(*x.shape[:-1],len(self.inputs))
                or x.dtype!=u.dtype or x.device!=u.device or x.dtype not in (torch.float32,torch.float64)):
            raise ValueError(f'{self.name} requires matching float state and input layouts')
        if not math.isfinite(dt) or dt<=0 or (substeps is not None and (type(substeps)!=int or substeps<1)):
            raise ValueError('positive time interval and integer substeps required')
        if self.name in LAYOUT:
            return solvers.step(self.name,x,u,dt=dt,substeps=substeps,**self.options)
        if self.name in ('K07','D06'):
            if substeps not in (None,1):
                raise ValueError('discrete models advance once per control interval')
            if self.name=='D06':
                return implicit_lateral(x,u,dt=dt,**self.options)
            out,q=delayed_bicycle(x[...,:5],x[...,5:],u,dt=dt,**self.options)
            return Transition(torch.cat((out.x,q),-1),out.valid,out.saturated)
        spinning=self._rate in (spatial_car,rolling)
        n=substeps or (max(1,math.ceil(dt/.001)) if spinning else 4)
        def rate(z,cmd):
            out=self._rate(z,cmd,**self.options)
            if not spinning:
                return out
            if self._rate is spatial_car:
                p=self.options.get('p',Params())
                k=p.cx*p.radius**2/p.inertia
            else:
                group=self.options['wheel']
                k=group.stiffness*group.radius**2/group.inertia
            stable=dt/n*k<2*out.aux['vlong'].amin(-1)
            return Rates(out.dx,out.valid & stable,out.aux)
        return integrate(rate,x,u,dt=dt,steps=n)

    def rollout(self,x,controls,**opts):
        if controls.ndim!=x.ndim+1 or len(controls)==0:
            raise ValueError('nonempty time-major controls required')
        alive=torch.ones_like(x[...,0],dtype=torch.bool)
        states,masks,saturated=[x],[],[]
        for u in controls:
            out=self.step(x,u,**opts)
            alive=alive & out.valid
            x=torch.where(alive[...,None],out.x,x)
            states.append(x)
            masks.append(alive)
            saturated.append(alive & out.saturated)
        return Transition(*map(torch.stack,(states,masks,saturated)))

    def linearize(self,x,u,**opts):
        """Local discrete A and B, one valid sample away from mode changes."""
        if x.ndim!=1 or not bool(self.step(x,u,**opts).valid):
            raise ValueError('one valid operating point required')
        return torch.func.jacrev(lambda z,a:self.step(z,a,**opts).x,argnums=(0,1))(x,u)


def get_model(name,**options):
    """Bind a model once. State and command names are in integration order."""
    if name in LAYOUT:
        state,inputs=LAYOUT[name]
        rate=None
    elif name=='A05':
        vehicle=options.setdefault('vehicle',fleet('port'))
        tags=[str(i+1)+side for i in range(len(vehicle.layout.axles)) for side in ('L','R')]
        spin='wheel' in options
        state='X Y yaw vx vy r'+(' '+' '.join('w'+k for k in tags) if spin else '')
        inputs=' '.join(prefix+k for prefix in ('d','T' if spin else 'Fx') for k in tags)
        rate=rolling if spin else multi_axle
    elif name in _EXTRA:
        state,inputs,rate=_EXTRA[name]
        if name=='K07':
            delay=options.pop('delay_steps',2)
            if type(delay)!=int or delay<0:
                raise ValueError('nonnegative integer delay required')
            state+=' '+' '.join('pending'+str(j) for j in range(delay))
    else:
        raise KeyError(f'no time stepping model for {name}')
    return VehicleModel(name,tuple(state.split()),tuple(inputs.split()),MappingProxyType(options),rate)
