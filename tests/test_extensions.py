import math
import json
from pathlib import Path
import pytest
import torch
from vehphys.heavy import fleet, loader, multi_axle, integrate, articulated, Joint
from vehphys.terrain_ext import Tracks, tracked, test_road as road, roughness, crosswind
from vehphys.special import mine_load
from vehphys.soil import Soil


def t(x):
    return torch.tensor(x,dtype=torch.double)


@pytest.mark.parametrize('fraction',[0.,.45,1.])
def test_axles(fraction):
    p=fleet('mine',fraction)
    x=t([0,0,0,7,0,0])
    u=x.new_zeros(8)
    r=multi_axle(x,u,vehicle=p)
    expected=mine_load(fraction)
    torch.testing.assert_close(r.aux['fz'],t([*expected['F'],*expected['R']]))
    u[4:]=-p.mass*.5
    z=multi_axle(x,u,vehicle=p)
    assert z.valid and z.dx[3].item()==pytest.approx(-2.)
    assert z.aux['fz'][:2].sum()-r.aux['fz'][:2].sum()==pytest.approx(p.mass*2*p.height/7)
    assert z.aux['fz'].sum()==pytest.approx(p.mass*p.gravity)
    control=u.detach().requires_grad_()
    result=multi_axle(x,control,vehicle=p)
    grad=torch.autograd.grad(result.dx[5],control)[0]
    assert grad[0]!=0 and torch.equal(grad[2:4],t([0.,0.]))
    control=u.clone()
    control[2]=1e-6
    assert not multi_axle(x,control,vehicle=p).valid


def test_road_force_balance_and_scale():
    x=t([0,0,0,2,0,0])
    u=x.new_zeros(12)
    for name in ('earth','moon','mars'):
        p=fleet(name)
        o=multi_axle(x,u,vehicle=p,road=road(x,'plane',slope=.08,bank=-.04))
        assert o.valid
        g=p.gravity/math.sqrt(1+.08**2+.04**2)
        torch.testing.assert_close(o.dx[3:5],t([-.08,.04])*g)
        assert o.aux['fz'].sum()==pytest.approx(p.mass*g)
        assert abs((o.aux['fy_body']**2+o.aux['fx_body']**2).sum())<1e-12


def test_uniform_zero_friction_and_rollback():
    p=fleet('port')
    x=t([[0,0,0,3,0,0],[44.2,0,0,3,0,0]])
    u=x.new_zeros(2,24)
    u[:,12:]=800.
    o=integrate(multi_axle,x,u,dt=.1,vehicle=p,road=road(x,'plane'),mu=0.)
    assert o.valid.tolist()==[True,False]
    assert o.saturated.all()
    torch.testing.assert_close(o.x[1],x[1])
    assert o.x[0,3]==3.
    assert not multi_axle(x,u,vehicle=p,mu=-1).valid.any()


def test_split_and_wind():
    x=t([5,0,0,8,0,0])
    p=fleet('farm')
    u=x.new_zeros(8)
    u[4:]=-10000.
    q=multi_axle(x,u,vehicle=p,road=road(x,'ice'))
    assert q.valid and q.aux['saturated'] and q.dx[5]<0
    assert crosswind(x,t([0.,-10.]))[1]<0
    assert crosswind(x,t([0.,0.])).abs().sum()==0


def test_loader_constraint_and_reverse():
    x=t([[1,2,.12,.24],[1,2,-.2,-.18]])
    u=t([[2,.1],[-3,-.08]])
    o=loader(x,u)
    g=x[:,3]
    r=o.dx[:,2]
    residual=u[:,0]*g.sin()-1.7*r*g.cos()-1.8*(r-u[:,1])
    torch.testing.assert_close(residual,torch.zeros_like(r))
    x[:,3]=.749
    assert integrate(loader,x,u,dt=.1).valid.tolist()==[False,True]


def test_hinge_impulse_and_power():
    p=Joint()
    x=t([1.,-2.,.09,.06,9.,.55,.08,.04])
    u=t([.06,100.,400.,-500.,350.])
    o=articulated(x,u)
    assert o.valid
    # Independent Newton-Euler balance about both centers, eliminating joint reaction.
    e=torch.stack([x[2:4].cos(),x[2:4].sin()],1)
    n=torch.stack([-e[:,1],e[:,0]],1)
    r=x[6:]
    a=o.dx[4:6]+t(p.cg)[:,None]*(n*o.dx[6:,None]-e*r[:,None]**2)
    F=o.aux['force']
    ext=torch.stack([F[:2].sum(0),F[2]])
    reactions=t(p.mass)[:,None]*a-ext
    torch.testing.assert_close(reactions[0],-reactions[1])
    torque=o.aux['moment']-t(p.cg)*((ext+reactions)*n).sum(1)
    torch.testing.assert_close(torque,t(p.inertia)*o.dx[6:])
    def energy(q):
        ang=q[2:4]
        normal=torch.stack([-ang.sin(),ang.cos()],1)
        v=q[4:6]+normal*(t(p.cg)*q[6:])[:,None]
        return .5*(t(p.mass)*v.square().sum(1)+t(p.inertia)*q[6:].square()).sum()
    power=torch.autograd.functional.jacobian(energy,x)@o.dx
    torch.testing.assert_close(power,F.sum(0)@x[4:6]+o.aux['moment']@r)
    assert not articulated(t([0,0,1.4,0,8,0,0,0]),u).valid


def test_track_symmetry_and_quadrature():
    p=Tracks(segments=1024)
    soil=Soil()
    x=t([0,0,0,3,0,0])
    u=t([3.15,3.15])
    o=tracked(x,u,vehicle=p)
    z=o.aux
    assert o.valid and z['slip_power']<0 and o.dx[5].abs()<1e-9
    a=.15*p.length/3.15/soil.shear_length
    expected=(soil.cohesion+float(z['pressure'])*math.tan(soil.phi))*p.width*p.length*(1+math.expm1(-a)/a)
    assert z['thrust'][0].item()==pytest.approx(expected,rel=1e-6)
    xx=x.repeat(2,1)
    d=tracked(xx,t([[3.1,3.3],[3.3,3.1]])).dx
    assert d[0,5]>0 and d[0,5]==pytest.approx(-d[1,5])
    assert tracked(x,t([3.,3.])).aux['thrust'].abs().sum()==0
    assert not tracked(x,t([0,0])).valid


def test_psd():
    x=torch.arange(1024,dtype=torch.double)/16
    z=roughness(x,16e-6,64.,96)
    f=torch.arange(1,97,dtype=x.dtype)/64
    torch.testing.assert_close(z.square().mean(),(16e-6*(f/.1)**(-2)/64).sum())
    assert z.mean().abs()<1e-12


@pytest.mark.parametrize('model,x,u,options',[
    (loader,[1.,1.,.2,.16],[3.,.05],{}),
    (articulated,[0.,0.,.04,.02,10,.4,.06,.04],[.04,34.,212.,300.,25.],{}),
    (multi_axle,[.15,.09,.02,6.,.13,.012],[.021,.019,-250,-250,-250,-250],dict(vehicle=fleet('farm'))),
    (tracked,[0,0,.05,2.9,.03,.04],[3.,3.15],{})])
def test_full_step_grad(model,x,u,options):
    def f(a,b):
        if model is multi_axle:
            # Rear modules are fixed constraints, not independent controls.
            b=torch.cat([b[:2],b.new_zeros(2),b[2:]])
        o=integrate(model,a,b,dt=.01,steps=1,**options)
        assert o.valid
        return o.x
    assert torch.autograd.gradcheck(f,(t(x).requires_grad_(),t(u).requires_grad_()),eps=1e-6,atol=1e-6)


def test_gradients_through_spatial_sampling():
    x=t([.123,.119,.022,6.,.08,.002])
    p=fleet('farm')
    u=t([.02,.018,0,0,-250,-250,-250,-250])
    def f(slope,h):
        surface=road(x,'paving',slope=slope,amplitude=h)
        o=integrate(multi_axle,x,u,vehicle=p,road=surface,dt=.005,steps=1)
        assert o.valid
        return o.x
    assert torch.autograd.gradcheck(f,(t(.04).requires_grad_(),t(.9).requires_grad_()))


def test_rejection_gradients():
    x=t([1.,2.,0.,.749]).requires_grad_()
    u=t([3.,.1]).requires_grad_()
    o=integrate(loader,x,u,dt=.1)
    assert not o.valid
    dx,du=torch.autograd.grad(o.x.sum(),(x,u))
    torch.testing.assert_close(dx,torch.ones_like(x))
    torch.testing.assert_close(du,torch.zeros_like(u))


def test_measurement_support():
    data=json.loads(Path('reports/measured.json').read_text())
    assert [d['split'] for d in data['records']]==['fit']*4+['validation','test','test']
    six,seven=data['records'][-2:]
    assert six['brake_windows']==0 and 'braking' not in six
    assert seven['braking']['rmse']<seven['coast']['rmse']
    for row in (six,seven):
        assert row['yaw']['failed']==0
        assert row['yaw']['D03']['rmse']<row['yaw']['zero_common']['rmse']


def test_rut_energy_and_branching():
    from vehphys.terrain_ext import rut_step
    x=t([0.,0.,0.,3.,0.,0.])
    cmd=t([3.,3.])
    surface=road(x,'plane')
    virgin=torch.zeros_like(surface.height)
    o,new=rut_step(x,cmd,surface,virgin)
    assert o.valid and new.max()>0 and virgin.max()==0
    a=tracked(x,cmd,road=surface,history=virgin)
    b=tracked(x,cmd,road=surface,history=new)
    assert b.aux['resistance'].max()<1e-8
    assert b.dx[3]>a.dx[3]
    assert a.aux['compaction']==pytest.approx(.55*a.aux['pressure']*a.aux['sinkage']/2.1)
    left=torch.zeros_like(new)
    left[65:]=new[65:]
    assert tracked(x,cmd,road=surface,history=left).dx[5]<0
    failed,unchanged=rut_step(x,t([-1,3]),surface,new)
    assert not failed.valid and torch.equal(unchanged,new)
    assert unchanged.data_ptr()!=new.data_ptr()
    with pytest.raises(ValueError):
        rut_step(x,cmd,surface,new,dt=.1)


def test_friction_switch_and_smooth_side_derivatives():
    from vehphys.equations import project
    def y(q):
        return project(q,t(0.),t(10.))[0]
    v=t(10.)
    h=1e-5
    assert (y(v)-y(v-h))/h==pytest.approx(1.)
    assert (y(v+h)-y(v))/h==pytest.approx(0.)
    assert torch.autograd.functional.jacobian(y,v)==pytest.approx(1.)


def test_rough_road_contact_rejection():
    p=fleet('port')
    x=t([0.,0.,0.,3.,0.,0.])
    o=integrate(multi_axle,x,x.new_zeros(24),vehicle=p,road=road(x,'paving',amplitude=150.))
    assert not o.valid and torch.equal(o.x,x)


def test_two_axle_reduction_and_equalizer():
    from vehphys import rhs,Params
    from vehphys.heavy import FleetVehicle
    from vehphys.special import Layout
    from vehphys.loading import Axle
    deck=Layout('symmetric',(Axle('F',1.4,1.6,20000),Axle('R',-1.4,1.6,20000)),
                (True,True),.65,(2.,2.,1.))
    p=FleetVehicle(deck,1500.,2500.,0.,0.,cornering_per_load=160000/(1500*9.81))
    x=t([1.,2.,.1,10.,.08,.05])
    u=t([.035,.03,-.005,-.005,150.,180.,250.,270.])
    o=multi_axle(x,u,vehicle=p)
    ref=rhs('W01',x,u,Params(a=1.4,b=1.4))
    torch.testing.assert_close(o.dx,ref.dx)
    surface=road(x,'rock',slope=.02)
    rover=fleet('moon')
    state=t([2.74,0.,0.,1.,0.,0.])
    act=t([.02,.02,0,0,0,0]+[0.]*6)
    out=multi_axle(state,act,vehicle=rover,road=surface,equalizer=True)
    assert out.valid
    f=out.aux['fz']
    torch.testing.assert_close(f[2:4],f[4:6])
    torch.testing.assert_close(f@t([1.,1.,0.,0.,-1.,-1.]),-rover.height*out.aux['fx_body'].sum())
    torch.testing.assert_close(f@t([.9,-.9]*3),-rover.height*out.aux['fy_body'].sum())
    assert not integrate(multi_axle,state,act,vehicle=rover,road=surface,dt=.025,steps=8).valid


def test_boundary_data_and_inventory():
    import csv
    from vehphys import LAYOUT, MODEL_IDS, get_model
    for file,source in [('model_scope',json.loads(Path('reports/cards.json').read_text(encoding='utf8'))),
                        ('scenario_scope',[q['id'] for q in json.loads(Path('scenarios.json').read_text(encoding='utf8'))['profiles']])]:
        entries=list(csv.DictReader(Path('docs',file+'.csv').read_text(encoding='utf8').splitlines(),delimiter=';'))
        assert len(entries)==len(source) and {r['id'] for r in entries}==set(source)
        assert all(None not in r and all(r.values()) for r in entries)
        if file=='model_scope':
            assert {r['id'] for r in entries if r['v1']=='Step'}==set(LAYOUT)
            assert {r['id'] for r in entries if r['release']=='Step'}==set(MODEL_IDS)
            assert set(LAYOUT)<set(MODEL_IDS)
            assert not any(k.startswith('N') for k in MODEL_IDS)
            current=json.loads(Path('reports/chassis130.json').read_text())['layouts']
            assert set(current)==set(MODEL_IDS)
            for k in MODEL_IDS:
                m=get_model(k)
                assert current[k]==dict(states=list(m.states),inputs=list(m.inputs))
    results=json.loads(Path('reports/field_runs.json').read_text())
    assert [k for k,v in results['cases'].items() if v['status']=='rejected']==['moon_rock']
    assert results['cases']['moon_equalizer']['trace'][-1]['t']==1.5


def test_influence_and_error_distribution():
    data=json.loads(Path('reports/influence.json').read_text())
    for number in [6,7]:
        group=[r for r in data if r['held_out']==number]
        assert {a['omitted'] for a in group}=={None,1,2,3,4}
        assert all(a['yaw']['fraction_improved']>.90 for a in group)
    r=json.loads(Path('reports/brake_threshold.json').read_text())
    assert r['selected']==min(r['sweep'],key=lambda row:row['validation']['mae'])
    assert r['paired']['fraction_improved']==pytest.approx(48/102)


def test_gradient_evidence_and_original_release():
    from vehphys import LAYOUT
    d=json.loads(Path('reports/audit_v1.json').read_text())
    assert set(d['models'])==set(LAYOUT)
    assert sum(r['entries'] for r in d['models'].values())==1280
    results=json.loads(Path('reports/extension_grad.json').read_text())
    for device,rows in results.items():
        assert len(rows)==5
        for row in rows.values():
            assert row['error']<(1e-6 if device.endswith('64') else .003)
