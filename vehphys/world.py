"""Immutable, action-conditioned downhill experiment. Synthetic SI parameters."""
from dataclasses import dataclass
import math
import random


@dataclass(frozen=True)
class Snapshot:
    tick: int = 0
    distance: float = 0.
    speed: float = 11.
    temperature: float = 25.
    seed: int = 41

    def observe(self):
        return (self.distance,self.speed,self.temperature)


def advance(state,retarder):
    """Retarder fraction of required braking. Residual goes to friction brakes."""
    if not isinstance(state,Snapshot) or type(retarder) not in (int,float) or not 0<=retarder<=1:
        raise ValueError('expected snapshot and bounded retarder fraction')
    dt=.5
    grade=.10+random.Random((state.seed<<32)+state.tick).uniform(-.002,.002)
    m=60000.
    demand=m*9.81*(grade-.015)/math.hypot(1,grade)
    electric=min(demand*retarder,400000/max(state.speed,1.))
    fade=max(0.,min(1.,(state.temperature-300)/250))
    friction=min(demand-electric,65000*(1-.75*fade))
    accel=(demand-electric-friction)/m
    speed=state.speed+accel*dt
    dx=(state.speed+speed)*dt/2
    heat=friction*dx
    temp=(state.temperature+heat/180000+dt*250*25/180000)/(1+dt*250/180000)
    return Snapshot(state.tick+1,state.distance+dx,speed,temp,state.seed)


def simulate(start,actions):
    states=[start]
    for a in actions:
        if len(states)>1200:
            raise ValueError('horizon')
        states.append(advance(states[-1],a))
        if states[-1].speed>=25 or states[-1].temperature>=600:
            break
    return tuple(states)


def tool(request):
    """Local allow-list, no path, source code, or environment state setters."""
    if type(request) is not dict:
        raise ValueError('request')
    if request=={'op':'models'}:
        return ['downhill']
    if set(request)!= {'op','model','actions'} or request['model']!='downhill' or request['op'] not in ('simulate','report'):
        raise ValueError('unsupported request')
    actions=request['actions']
    if type(actions) is not list or not 1<=len(actions)<=1200 or any(
            type(a) not in (int,float) or not 0<=a<=1 for a in actions):
        raise ValueError('actions')
    result=simulate(Snapshot(),actions)
    if request['op']=='simulate':
        return [s.observe() for s in result]
    return dict(steps=len(result)-1,peak_C=max(s.temperature for s in result),
                peak_mps=max(s.speed for s in result),cutoff=result[-1].speed>=25 or result[-1].temperature>=600)
