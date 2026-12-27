"""Straight-lane D02 tasks. Observations contain current state only."""
import torch
from .core import step, Params


def transition(x, action, speed=12., params=Params()):
    if x.shape[-1]!=4 or action.shape!=x.shape[:-1]:
        raise ValueError('D02 batch or action shape')
    u=torch.stack([action.clamp(-.22,.22),torch.full_like(action,speed),torch.zeros_like(action)],-1)
    out=step('D02',x,u,params,dt=.05,substeps=2)
    cost=(out.x.square()*x.new_tensor([1,8,.05,.2])).sum(-1)+2*u[...,0].square()
    done=(~out.valid)|(out.x[...,0].abs()>2.)|(~torch.isfinite(action))
    return out.x,torch.where(done,-100.-cost.nan_to_num(),-cost),done


def matrices(speed=12.,params=Params()):
    basis=torch.eye(5,dtype=torch.double)
    out=transition(basis[:,:4],.1*basis[:,4],speed,params)[0]
    return out[:4].T,out[4]*10


def environment(speed=12.,limit=80):
    import gymnasium as gym
    import numpy as np

    class Lane(gym.Env):
        observation_space=gym.spaces.Box(-np.inf,np.inf,(4,),dtype=np.float64)
        action_space=gym.spaces.Box(-.22,.22,(1,),dtype=np.float64)

        def reset(self,*,seed=None,options=None):
            super().reset(seed=seed)
            self.t=0
            self.x=torch.tensor([self.np_random.uniform(-1,1),0.,0.,0.],dtype=torch.double)
            return self.x.numpy().copy(),{}

        def step(self,action):
            if not self.action_space.contains(action):
                raise ValueError('action outside space')
            self.x,reward,done=transition(self.x,self.x.new_tensor(action[0]),speed)
            self.t+=1
            return self.x.numpy().copy(),float(reward),bool(done),self.t>=limit,{}
    return Lane()
