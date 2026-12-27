import json
from pathlib import Path
import pytest
import torch
from vehphys.world import Snapshot,simulate,tool
from vehphys.driving import transition,matrices


def report(name):
    return json.loads(Path('reports',name+'.json').read_text())


def test_recordings():
    data=report('real07')
    assert [d['split'] for d in data['trials']]==['fit']*4+['validation','test','test']
    assert len(report('revsted07_verified'))==7
    for row in data['trials'][-2:]:
        assert row['rmse']<min(row['nominal'],row['zero'])
        assert row['n']==75*row['windows']
    assert max(report('scenarios07')['brake_grade_error_mps'].values())<1e-8


def test_calibration_and_api():
    from vehphys.calibration import revsted_command
    from vehphys import __version__
    assert __version__=='1.3.0'
    sw=torch.tensor([0.,1.],dtype=torch.double,requires_grad=True)
    gain,offset=report('real07')['gain_offset']
    commands=revsted_command(sw,torch.full_like(sw,12.))
    torch.testing.assert_close(commands[:,0],gain*sw+offset)
    torch.testing.assert_close(torch.autograd.grad(commands[:,0].sum(),sw)[0],torch.full_like(sw,gain))
    with pytest.raises(ValueError):
        revsted_command(sw,torch.full_like(sw,25.))


def test_replay_and_termination():
    from vehphys.driving import environment
    import numpy as np
    rows=report('replay11')
    assert len(rows)==201 and all(a['t']==i*.02 for i,a in enumerate(rows))
    env=environment(limit=1)
    x,_=env.reset(seed=17)
    y,_=env.reset(seed=17)
    np.testing.assert_array_equal(x,y)
    assert env.step(np.zeros(1))[3]
    assert report('world10')['0.0']['report']['cutoff']


def test_derivatives():
    d=report('grad08')
    assert max(map(max,d['cross']['errors']))<1e-7
    for row in d['hardware'].values():
        y,a,b=row['gradient']
        assert abs(a-b)<.001 and y>0


def test_feedback():
    x=torch.tensor([[1.,.04,0,0],[-1.,-.04,0,0]],dtype=torch.double)
    a=x.new_tensor([.1,-.1])
    A,B=matrices()
    y,reward,done=transition(x,a)
    torch.testing.assert_close(y,x@A.T+a[:,None]*B)
    assert not done.any() and reward[0]==reward[1]
    runs=report('driving09')['runs']
    assert runs['MPC_12']['reward']>runs['open_12']['reward']


def test_isolation():
    s=Snapshot()
    a=simulate(s,[0.]*400)
    b=simulate(s,[0.]*100+[.8]*300)
    assert a[:101]==b[:101] and a[101]!=b[101]
    assert b==simulate(s,[0.]*100+[.8]*300)
    assert a!=simulate(Snapshot(seed=99),[0.]*400)
    assert s.tick==0 and len(s.observe())==3


@pytest.mark.parametrize('bad',[{'op':'write'},dict(op='simulate',model='downhill',actions=[float('nan')]),
    dict(op='report',model='downhill',actions=[0],speed=0),dict(op='simulate',model='downhill',actions=[0]*1201)])
def test_tool_refuses(bad):
    with pytest.raises(ValueError):
        tool(bad)
