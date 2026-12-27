"""Directional checks on batched, multiple-step movement including road parameters."""
import json
from pathlib import Path
import torch
from vehphys.heavy import loader,articulated,integrate,fleet,multi_axle
from vehphys.terrain_ext import tracked,test_road
from vehphys.parking import implicit_lateral

def trial(key,device,dtype):
    def array(a):
        return torch.tensor(a,device=device,dtype=dtype)
    x,u={
        'loader':([1.,1.,.11,.15],[2.,.09]),
        'truck':([.231,.112,.04,7.,.04,.01],[.03,.026,-20000.,-18000.,-8000.,-8500.]),
        'trailer':([0.,0.,.04,.014,8.,.26,.05,.03],[.03,40.,100.,-120.,25.]),
        'tracks':([0.,0.,0.,3.,.02,.01],[3.12,3.21]),
        'parking':([.01,.002],[.05,.21])
    }[key]
    x=array(x).repeat(8,1)
    u=array(u).repeat(8,1)
    scale=torch.linspace(.92,1.08,8,device=device,dtype=dtype)
    def objective(param):
        q=x
        a=u*scale[:,None]*param[0]
        if key=='truck':
            road=test_road(q,'paving',slope=param[1],amplitude=param[2])
            a=torch.cat([a[:,:2],a.new_zeros((8,2)),a[:,2:]],1)
        ok=torch.ones(8,dtype=torch.bool,device=device)
        for _ in range(8):
            if key=='truck':
                out=integrate(multi_axle,q,a,dt=.01,steps=1,vehicle=fleet('mine',.6),road=road)
            elif key=='parking':
                out=implicit_lateral(q,a,dt=.01)
            else:
                out=integrate(dict(loader=loader,trailer=articulated,tracks=tracked)[key],q,a,dt=.01,steps=1)
            q=out.x
            ok=ok&out.valid
        if not ok.all():
            raise ValueError(key)
        return (q*torch.arange(1,q.shape[-1]+1,device=device)).mean()
    params=array([1.,.04,.8] if key=='truck' else [1.]).requires_grad_()
    result=objective(params)
    grad=torch.autograd.grad(result,params)[0]
    h=1e-5 if dtype==torch.float64 else .002
    with torch.no_grad():
        fd=torch.stack([(objective(params+e)-objective(params-e))/(2*h)
                       for e in torch.eye(len(params),dtype=dtype,device=device)*h])
    error=((grad-fd).abs()/(1+fd.abs())).max().item()
    assert error<(1e-6 if dtype==torch.float64 else .003),(key,device,grad,fd)
    return dict(value=float(result.detach()),ad=grad.tolist(),fd=fd.tolist(),error=error)


if __name__=='__main__':
    torch.set_num_threads(1)
    results={}
    for device in (['cpu','cuda'] if torch.cuda.is_available() else ['cpu']):
        for dtype in (torch.float64,torch.float32):
            key=device+'_'+str(dtype)
            results[key]={}
            for k in ('loader','truck','trailer','tracks','parking'):
                r=trial(k,device,dtype)
                results[key][k]=r
                print(key,k,r['error'],flush=True)
    Path('reports/extension_grad.json').write_text(json.dumps(results,allow_nan=False,indent=2))
