"""D01 independent analytic RHS, rollout gradients and end-to-end costs."""
import sys
from pathlib import Path
import json
import time
import numpy as np
import torch
from vehphys import step, rhs, Params


def equation(z, stack):
    v,r,d,u=[z[i] for i in range(4)]
    f=80000*(d-(v+1.2*r)/u)
    b=-80000*(v-1.6*r)/u
    return stack([(f+b)/1500-u*r,(1.2*f-1.6*b)/2500])


def cross():
    sys.path.insert(0,str(Path('.local_refs/optional').resolve()))
    import casadi as ca
    import jax
    import jax.numpy as jnp
    jax.config.update('jax_enable_x64',True)
    z=ca.SX.sym('z',4)
    y=equation(z,lambda a:ca.vertcat(*a))
    fn=ca.Function('f',[z],[y,ca.jacobian(y,z)])
    def pt(t):
        return rhs('D01',t[:2],t[2:]).dx
    errs=[]
    for speed in (5.,12.,25.):
        a=np.array([.2,.05,.03,speed])
        t=torch.from_numpy(a)
        ref=pt(t).numpy()
        J=torch.autograd.functional.jacobian(pt,t).numpy()
        cj,jc=fn(a)
        jj=jax.jacfwd(lambda x:equation(x,jnp.stack))(a)
        fd=np.stack([(equation(a+h,np.stack)-equation(a-h,np.stack))/2e-5 for h in np.eye(4)*1e-5],1)
        errs.append([np.max(abs(ref-equation(a,np.stack))),np.max(abs(ref-np.array(cj).ravel())),
                     np.max(abs(J-jc.full())),np.max(abs(J-np.array(jj))),np.max(abs(J-fd))])
    assert np.max(errs)<1e-7
    return dict(errors=errs,jax=jax.__version__,casadi=ca.__version__)


def trajectory(device,dtype):
    x=torch.zeros(2,device=device,dtype=dtype)
    def loss(val):
        q=x
        for i in range(256):
            o=step('D01',q,torch.stack([val,x.new_tensor(12.)]),dt=.01,substeps=1)
            q=o.x
        return q[1]
    a=x.new_tensor(.03,requires_grad=True)
    y=loss(a)
    grad=float(torch.autograd.grad(y,a)[0])
    diff=float((loss(a.detach()+.001)-loss(a.detach()-.001))/.002)
    assert abs(grad-diff)<.001
    return [float(y.detach()),grad,diff]


def profile(device,dtype,n):
    x=torch.zeros(n,2,device=device,dtype=dtype)
    u=x.new_tensor([.03,12.]).expand(n,2)
    def run():
        state=x
        for _ in range(30):
            state=step('D01',state,u,dt=.01,substeps=1).x
        if device=='cuda':
            torch.cuda.synchronize()
        return float(state[0,1])
    run()
    times=[]
    for _ in range(3):
        start=time.perf_counter()
        val=run()
        times.append(time.perf_counter()-start)
    return dict(n=n,median_ms=1000*np.median(times),states_per_s=30*n/np.median(times),yaw=val)


def modes():
    q=torch.linspace(-2,2,401,dtype=torch.double,requires_grad=True)
    out=[]
    for name,f in [('hard',q.clamp(-1,1)),('smooth',q.tanh()),('linear',q)]:
        j=torch.autograd.grad(f.sum(),q)[0]
        out.append(dict(name=name,peak=float(f.detach().abs().max()),slope_at_1_5=float(j[350]),
                        rmse=float((f.detach()-q.detach().clamp(-1,1)).square().mean().sqrt())))
    return out


if __name__=='__main__':
    torch.set_num_threads(1)
    d=dict(torch=str(torch.__version__),modes=modes(),hardware={},cuda=torch.cuda.get_device_name() if torch.cuda.is_available() else None)
    for dev in (['cpu','cuda'] if d['cuda'] else ['cpu']):
        for dtype in (torch.float32,torch.float64):
            result=dict(gradient=trajectory(dev,dtype),times=[profile(dev,dtype,n) for n in (1,256,8192)])
            print(dev,dtype,result['gradient'],flush=True)
            d['hardware'][dev+'_'+str(dtype)]=result
    Path('reports/torch08.json').write_text(json.dumps(d,indent=2,allow_nan=False))
    d['cross']=cross()
    Path('reports/grad08.json').write_text(json.dumps(d,indent=2,allow_nan=False))
    print(d['cross'])
