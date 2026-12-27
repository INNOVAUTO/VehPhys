"""Independent small-signal solution, spatial convergence and catalog extraction."""
import json
from pathlib import Path
import torch
from vehphys import MODEL_IDS,get_model
from vehphys.chassis import spatial_car
from vehphys.terrain import Road
from vehphys.heavy import fleet
from vehphys.wheels import WheelGroup


def lateral():
    # Assemble the descriptor form without using the implementation's elimination.
    t=torch.float64
    M=torch.eye(5,dtype=t)
    M[0,0],M[0,3],M[3,0],M[3,3]=1500.,-576.,-576.,580.+576*.48
    M[1,1]=2500.
    U=12.
    K=torch.tensor([[-160000/U,32000/U-1500*U,0,0,80000],
                    [32000/U,-320000/U,0,0,96000],
                    [0,0,0,1,0],[0,576*U,576*9.81-57000,-4800,0],
                    [0,0,0,0,0]],dtype=t)
    # Eliminate the lateral acceleration term m_s h (v_dot + U r) on the left.
    x=torch.zeros(4,dtype=t)
    u=x.new_tensor([.025,U])
    reference=torch.matrix_exp(.5*torch.linalg.solve(M,K))[:4,4]*u[0]
    errors=[]
    for n in (25,50,100):
        final=get_model('D08').rollout(x,u.repeat(n,1),dt=.5/n,substeps=1)
        assert final.valid.all()
        errors.append(float((final.x[-1]-reference).abs().max()))
    assert errors[-1]<2e-7 and min(a/b for a,b in zip(errors,errors[1:]))>12
    return dict(max_abs=errors,reference=reference.tolist())


def run():
    torch.set_num_threads(1)
    cases=['Straight coasting','Steering step','Split friction braking','Left wheel bump','Combined steering and braking']
    y,x=torch.meshgrid(torch.arange(-5,46,.125,dtype=torch.double),
                       torch.arange(-5,11,.125,dtype=torch.double),indexing='ij')
    z=.014*torch.exp(-((x-2.7)/.52)**2-((y-30.8)/.44)**2)
    mu=torch.where((y>20)&(y<24),torch.full_like(x,.16),torch.full_like(x,.87))
    road=Road(z,mu,mu,0*z,(-5,-5),.125)
    m=get_model('W04',road=road)
    x0=x.new_tensor([[0,10*i,.55,0,0,0,10,0,0,0,0,0]+[31.25]*4 for i in range(len(cases))])
    u=x.new_zeros(len(cases),8)
    u[1,:2]=.035
    u[2,4:]=-190.
    u[4,:2]=.028
    u[4,4:]=-140.
    traces=[[] for _ in cases]
    states=[]
    for n in (5,10):
        stepper=m.rollout(x0,u.repeat(80,1,1),dt=.005,substeps=n)
        assert stepper.valid.all(),torch.where(~stepper.valid)
        states.append(stepper.x)
    err=(states[1]-states[0]).abs().amax(0)
    assert err.max()<.005,err
    values=states[1]
    check=spatial_car(values,u.expand(len(values),-1,-1),road=road)
    assert check.valid.all() and check.aux['dissipation'].min()>=-1e-8
    assert abs(values[-1,0,0]-4)<1e-9 and abs(values[-1,0,3])<1e-10
    assert values[-1,1,3]>0 and values[-1,1,11]>0 and values[-1,2,11]<0
    for i in range(len(cases)):
        for j,row in enumerate(values[:,i]):
            traces[i].append(dict(time=j*.005,speed=row[6].item(),yaw_rate=row[11].item(),
                roll_deg=float(row[3].rad2deg()),pitch_deg=float(row[4].rad2deg()),
                loads=check.aux['fz'][j,i].tolist(),spin=row[12:].tolist(),
                active=bool(check.aux['saturated'][j,i])))
    catalog={}
    for k in MODEL_IDS:
        model=get_model(k)
        catalog[k]=dict(states=model.states,inputs=model.inputs)
    variants={}
    for name in ['port','mine','farm','moon','mars']:
        model=get_model('A05',vehicle=fleet(name),wheel=WheelGroup(.5,60,10000))
        variants[name]=dict(states=model.states,inputs=model.inputs)
    hard=u[2].clone()
    hard[4:]=-275.
    stop=m.rollout(x0[2],hard.repeat(80,1),dt=.005,substeps=5)
    assert not stop.valid[-1]
    first=int((~stop.valid).nonzero()[0,0])
    assert torch.equal(stop.x[-1],stop.x[first])
    data=dict(roll=lateral(),layouts=catalog,variants=variants,
              braking_rejection=dict(torque_Nm=-275,first_rejected_interval_s=[first*.005,(first+1)*.005]),
              trials=[
        dict(name=name,trace=series,max_abs=err[i].tolist()) for i,(name,series) in enumerate(zip(cases,traces))])
    for r in data['trials']:
        print(r['name'],r['trace'][-1]['yaw_rate'],max(r['max_abs']),flush=True)
    print(data['roll'])
    Path('reports/chassis130.json').write_text(json.dumps(data,indent=2,allow_nan=False))


if __name__=='__main__':
    run()
