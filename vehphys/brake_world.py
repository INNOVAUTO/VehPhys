"""Action-conditioned downhill dynamics with a learned friction force.

States: speed in m/s and lumped brake temperature in degrees Celsius.
The downhill grade and commanded retarder share are exogenous inputs.
"""
import torch


def features(x, share, grade):
    v, temp = x.unbind(-1)
    v,temp,share,grade = torch.broadcast_tensors(v,temp,share,grade)
    p = (v-12)/6
    q = (temp-300)/250
    a = share-.5
    b = (grade-.10)/.02
    return torch.stack((torch.ones_like(v),p,q,a,b,p*p,q*q,a*a,b*b,
                        p*q,p*a,p*b,q*a,q*b,a*b,q.relu()),-1)


def brakes(v,share,grade):
    demand = 60000*9.81*(grade-.015)/torch.sqrt(1+grade.square())
    electric = torch.minimum(demand*share,400000/v.clamp_min(1.))
    return demand-electric


def balance(state, residual, force):
    v,t = state.unbind(-1)
    speed = v+.5*(residual-force)/60000
    distance = (speed+v)*.25
    temperature = (180000*t+force*distance+125*25)/(180000+125)
    return torch.stack((speed,temperature),-1)


def predict(state, share, grade, weights, constrained=True):
    if (state.shape[-1]!=2 or not torch.isfinite(state).all() or
            not torch.all((share>=0)&(share<=1)) or not torch.all((grade>.015)&(grade<.25))
            or (state[...,0]<=0).any() or not torch.isfinite(weights).all()):
        raise ValueError("finite positive downhill speed, bounded share and grade required")
    f = features(state,share,grade) @ weights
    if not constrained:
        return state+f
    demand = brakes(state[...,0],share,grade)
    force = torch.minimum(demand,(60000*f).clamp(0,65000))
    return balance(state,demand,force)


def rollout(initial, actions, grades, weights, constrained=True):
    """Time-major tensors with optional batch dimensions. No teacher forcing."""
    if actions.shape!=grades.shape or actions.ndim<1 or not len(actions):
        raise ValueError("matching, nonempty input sequences required")
    x = initial
    series = []
    for a,g in zip(actions,grades):
        x = predict(x,a,g,weights,constrained)
        series.append(x)
    return torch.stack(series)
