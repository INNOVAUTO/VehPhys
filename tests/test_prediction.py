import torch
from vehphys.prediction import ctra
from vehphys import step


def test_limits():
    state = torch.tensor([0.,0.,0.,2.,3.,0.],dtype=torch.float64,requires_grad=True)
    y = ctra(state, 2.)
    assert y[0] == 10 and y[1] == 0
    assert abs(torch.autograd.grad(y[1],state)[0][5]-12.) < 1e-12
    assert torch.autograd.gradcheck(lambda x: ctra(x, 2.),(state,))
    assert torch.equal(ctra(state,0.),state)


def test_convergence():
    x = torch.tensor([[1.,2.,.4,-3.,a,r] for r in (0.,1e-9,.39999,.40001,-.7,2.)
                      for a in (0.,2.)],dtype=torch.float64)
    ref = ctra(x,1.)
    torch.testing.assert_close(ctra(ctra(x,.3),.7),ref,atol=1e-12,rtol=1e-12)
    errors = []
    for n in (4,8,16,32):
        y = step("G04",x,x.new_empty(len(x),0),dt=1.,substeps=n)
        assert y.valid.all()
        errors.append(float((y.x-ref).abs().max()))
    print("G04 RK4 errors", errors)
    assert all(14 < a/b < 18 for a,b in zip(errors,errors[1:]))
