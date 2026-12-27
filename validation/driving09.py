"""Small matched-budget lane benchmark. CPU, full state feedback."""
import json
from pathlib import Path
import torch
from vehphys.driving import matrices,transition,environment


def controllers(A,B,h=12):
    Q=torch.diag(A.new_tensor([1,8,.05,.2]))
    P=Q.clone()
    for _ in range(h):
        K=(B@P@A)/(2+B@P@B)
        P=Q+A.T@P@(A-B[:,None]*K)
    T=torch.cat([torch.linalg.matrix_power(A,i) for i in range(1,h+1)])
    S=A.new_zeros((4*h,h))
    for i in range(h):
        for j in range(i+1):
            S[4*i:4*i+4,j]=torch.linalg.matrix_power(A,i-j)@B
    W=torch.block_diag(*([Q]*h))
    H=S.T@W@S+2*torch.eye(h,dtype=A.dtype)
    gain=torch.linalg.solve(H,S.T@W@T)
    noise=.065*torch.randn(128,h,generator=torch.Generator().manual_seed(25),dtype=A.dtype)
    def mppi(x):
        U=(-x@gain.T)[:,None,:]+noise
        U=U.clamp(-.22,.22)
        Y=(x@T.T)[:,None,:]+U@S.T
        cost=((Y@W)*Y).sum(-1)+2*U.square().sum(-1)
        return ((-cost/.08).softmax(-1)*U[:,:,0]).sum(-1)
    return K,gain,mppi


def learn(A,B,K):
    data=torch.randn(512,4,dtype=A.dtype)*A.new_tensor([.5,.04,.15,.1])
    action=.06*torch.randn(512,dtype=A.dtype)
    target=transition(data,action)[0]
    X=torch.cat([data,action[:,None]],1)
    dynamics=torch.linalg.lstsq(X,target).solution
    imitation=torch.linalg.lstsq(data,(data@K).clamp(-.22,.22)).solution
    # Deterministic policy gradient through the fitted transition.
    policy=imitation.clone().requires_grad_()
    opt=torch.optim.Adam([policy],lr=.006)
    for _ in range(40):
        x=data[:64]
        loss=0.
        for j in range(32):
            u=(-x@policy).clamp(-.22,.22)
            x=torch.cat([x,u[:,None]],1)@dynamics
            loss=loss+((x.square()*A.new_tensor([1,8,.05,.2])).sum(-1)+2*u.square()).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()
    # Trajectory head predicts all 12 future lane errors from current state.
    states=[data]
    for i in range(12):
        x=states[-1]
        states.append(x@A.T-(x@K)[:,None]*B)
    head=torch.linalg.lstsq(data,torch.stack(states[1:])[:,:,0].T).solution
    return imitation,policy.detach(),head,dynamics


def pinn():
    from vehphys import rhs
    t=torch.linspace(0,.5,65,dtype=torch.double)[:,None].requires_grad_()
    net=torch.nn.Sequential(torch.nn.Linear(1,24),torch.nn.Tanh(),torch.nn.Linear(24,2)).double()
    opt=torch.optim.Adam(net.parameters(),lr=.015)
    command=t.new_tensor([.03,12.]).expand(len(t),2)
    for i in range(201):
        z=t*net(t)
        dz=torch.cat([torch.autograd.grad(a.sum(),t,create_graph=True)[0] for a in z.T],1)
        loss=(dz-rhs('D01',z,command).dx).square().mean()
        if not i:
            start=loss.item()
        opt.zero_grad()
        t.grad=None
        loss.backward()
        opt.step()
    return [start,loss.item()]


def main():
    torch.set_num_threads(1)
    torch.manual_seed(29)
    A,B=matrices()
    K,G,mppi=controllers(A,B)
    bc,policy,head,dyn=learn(A,B,K)
    assert torch.allclose(G[0],K,atol=1e-10)
    controls={'MPC':lambda x:-x@G[0],'iLQR':lambda x:-x@K,'MPPI':mppi,
              'BC':lambda x:-x@bc,'model_RL':lambda x:-x@policy,
              'trajectory':lambda x:-.15*(x@head)[:,-1]-.5*x[:,1],
              'open':lambda x:x[:,0]*0}
    test=torch.randn(128,5,dtype=A.dtype)*.05
    y=transition(test[:,:4],test[:,4].clamp(-.22,.22))[0]
    proxy=test[:,:4]@A.T+.8*test[:,4:]*B
    residual=test@dyn-proxy
    report=dict(pinn=pinn(),policy=policy.tolist(),head=head.tolist(),
                proxy_rmse=float((proxy-y).square().mean().sqrt()),
                corrected_rmse=float((proxy+residual-y).square().mean().sqrt()),runs={})
    for speed in (12.,18.):
        for name,fn in controls.items():
            x=A.new_tensor([[1.,.04,0,0],[-1.,-.04,0,0],[1.95,.13,0,0],[.5,-.05,0,0]])
            total=x.new_zeros(4)
            alive=torch.ones(4,dtype=torch.bool)
            history=[]
            for i in range(80):
                u=fn(x).clamp(-.22,.22)
                new,reward,done=transition(x,u,speed)
                total+=reward*alive
                x=torch.where(alive[:,None],new,x)
                history.append(torch.stack([x[:,0],u*alive,reward*alive,(alive&done).double()],1).tolist())
                alive=alive&~done
            report['runs'][name+'_'+str(int(speed))]=dict(reward=float(total.mean()),exits=int((~alive).sum()),trace=history)
    from gymnasium.utils.env_checker import check_env
    check_env(environment(),skip_render_check=True)
    Path('reports/driving09.json').write_text(json.dumps(report,allow_nan=False))
    print(report['pinn'],report['corrected_rmse'])
    print([(k,round(v['reward'],2),v['exits']) for k,v in report['runs'].items()])


if __name__=='__main__':
    main()
