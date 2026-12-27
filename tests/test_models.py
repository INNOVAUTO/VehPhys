"""Regression tests for the implemented scope. No network or field data required."""

from pathlib import Path
import json
import math

import pytest
import torch

from vehphys import LAYOUT, Params, rhs, step, rollout, linearize
from vehphys.core import project, tire_force
from vehphys.components import sample_grid, wheel_sites, relax, dugoff, soil_stress
from validation.verify import example, check_local
from validation.external import check_cr, check_whipple, check_vds


def t(v):
    return torch.tensor(v, dtype=torch.float64)


@pytest.mark.parametrize("name", list(LAYOUT))
def test_derivative_and_batch(name):
    check_local(name)


def test_layout_physical_signs():
    x = t([0, 0, 0.3, -1, 0.2])
    v = -1.0
    r = v * math.tan(0.2) / 2.8
    y = step("K03", x, t([0, 0]), dt=0.5)
    assert y.valid
    psi = 0.3 + r * 0.5
    truth = t(
        [
            v / r * (math.sin(psi) - math.sin(0.3)),
            v / r * (math.cos(0.3) - math.cos(psi)),
            psi,
            v,
            0.2,
        ]
    )
    torch.testing.assert_close(y.x, truth, atol=1e-10, rtol=1e-10)
    dx = rhs("A01", t([0, 0, 0, -1, 0, 0.03]), t([0, 0])).dx
    assert dx[5] > 0


def test_d01_steady():
    p = Params()
    U = 15.0
    K = p.m * (p.b / p.cf - p.a / p.cr) / (p.a + p.b)
    expected = U * 0.04 / (p.a + p.b + K * U**2)
    rr = rollout("D01", t([0, 0]), t([0.04, U]).repeat(150, 1), dt=0.04, substeps=1)
    assert rr.valid.all()
    assert abs(float(rr.x[-1, 1]) - expected) < 1e-9


def test_state_representation():
    x, u = example("D03")
    a = rhs("D03", x, u).dx
    v = x[3:5].norm()
    beta = torch.atan2(x[4], x[3])
    y = x.clone()
    y[3], y[4] = v, beta
    b = rhs("D04", y, u).dx
    torch.testing.assert_close(a[:3], b[:3])
    torch.testing.assert_close(a[3], b[3] * beta.cos() - b[4] * v * beta.sin())
    torch.testing.assert_close(a[4], b[3] * beta.sin() + b[4] * v * beta.cos())
    torch.testing.assert_close(a[5], b[5])


def test_axle_and_wheel_equivalence():
    x = t([2, 3, 0.1, 15, 0.1, 0])
    f = rhs("D03", x, t([0.02, 400, 300]))
    g = rhs("W01", x, t([0.02, 0.02, 0, 0, 200, 200, 150, 150]))
    torch.testing.assert_close(f.dx, g.dx)
    with pytest.raises(ValueError):
        rhs("D03", x, t([0, 0, 0]), mu=t([0.3, 0.9, 0.3, 0.9]))


def test_w02_power_and_mirror():
    x = t([0, 0, 0, 12, 0, 0, 32, 32, 32, 32])
    u = t([0] * 8)
    a = rhs("W02", x, u, mu=t([0.8, 0.2, 0.8, 0.2]))
    b = rhs("W02", x, u, mu=t([0.2, 0.8, 0.2, 0.8]))
    # Forward-left-up: left brake dominates, Mz = -y*Fx > 0.
    assert a.dx[5] > 0 and a.aux["saturated"]
    torch.testing.assert_close(a.dx[5], -b.dx[5])
    assert (a.aux["fx"] * (a.aux["vlong"] - x[6:] * 0.32) <= 0).all()
    c = rhs("W02", x, u, mu=0.0)
    assert c.dx[3:].abs().max() == 0


def test_guards():
    x, u = example("W02")
    bad = x.clone()
    bad[3] = 0
    y = step("W02", torch.stack((x, bad)), u.repeat(2, 1))
    assert y.valid.tolist() == [True, False]
    torch.testing.assert_close(y.x[1], bad)
    assert not step("W02", x, u, mu=-1.0).valid
    with pytest.raises(ValueError):
        linearize("W02", bad, u)
    with pytest.raises(ValueError):
        Params(iz=-3)
    with pytest.raises(ValueError):
        step("W02", x, u, dt=0)
    invalid = rollout("K03", t([0, 0, 0, 2, 0.64]), t([[0, 1], [0, -0.5]]), dt=0.05)
    assert not invalid.valid.any()
    torch.testing.assert_close(invalid.x[-1], invalid.x[0])


def test_tire_limits():
    q = t([0, 0.001, 0.2, -0.2, 0.9])
    force = t([4000] * len(q))
    for kind in ("linear", "magic", "fiala"):
        y = tire_force(q, 80000.0, force, kind)
        assert (y * q <= 0).all()
        torch.testing.assert_close(y, -tire_force(-q, 80000.0, force, kind))
        fx, fy, _ = project(q * 9000, y, force)
        assert (torch.hypot(fx, fy) <= force + 1e-8).all()
    pair, mask = dugoff(q, q, 80000, 40000, force)
    assert mask.all() and (pair.norm(dim=-1) <= force + 1e-8).all()
    assert not dugoff(t(-1), t(0.01), 1, 1, t(1))[1]
    assert relax(t(1), t(2), t(0), 1.0, 0.1) == 1


@pytest.mark.parametrize("name", ["V01", "V02", "V03", "V04"])
def test_static_vertical_equilibrium(name):
    x, u = example(name)
    x.zero_()
    u.zero_()
    assert rhs(name, x, u).dx.abs().max() == 0
    u[0] = 0.01
    assert rhs(name, x, u).dx[-1 if name == "V01" else -len(u)] > 0


def test_terrain():
    grid = t([[0.0, 1.0, 2.0], [2.0, 3.0, 4.0], [4.0, 5.0, 6.0]])
    point = t([0.25, 0.75]).requires_grad_()
    sample, mask = sample_grid(grid, point, (0.0, 0.0), 1.0)
    assert mask and sample == 1.75
    torch.testing.assert_close(torch.autograd.grad(sample, point)[0], t([1, 2]))
    wheels = wheel_sites(t([0, 0, 0]))
    assert wheels.shape == (4, 2) and wheels[0, 1] > 0 > wheels[1, 1]
    assert not sample_grid(grid, t([3, 0]), (0.0, 0.0), 1.0)[1]
    pressure, shear = soil_stress(
        t([0.0, 0.01, 0.02]), t([0.01] * 3), 0.2, 100, 5000, 1.0, 100, 0.4, 0.02
    )
    assert shear[0] == 0 and shear[2] > shear[1] > 0 and pressure[2] == 2 * pressure[1]


def test_parameter_and_action_gradient():
    x = t([0, 0, 0, 12, 0.06, 0.01])

    def loss(cf, d):
        p = Params(cf=cf)
        U = torch.stack((d, d * 0, d * 0)).repeat(10, 1)
        y = rollout("D03", x, U, p, substeps=1)
        assert bool(y.valid.all())
        return y.x[-1, 5]

    c = t(77000).requires_grad_()
    d = t(0.022).requires_grad_()
    a, b = torch.autograd.grad(loss(c, d), (c, d))
    torch.testing.assert_close(a, (loss(c + 1, d) - loss(c - 1, d)) / 2, atol=1e-12, rtol=1e-5)
    torch.testing.assert_close(
        b, (loss(c, d + 1e-6) - loss(c, d - 1e-6)) / 2e-6, atol=1e-9, rtol=1e-5
    )


def test_real_adapters():
    assert check_cr()["dimensions"]["mb"] == 29
    assert check_whipple()["rhs_max_abs"] < 1e-10


def test_optional_numpy():
    observed = check_vds()
    if "status" in observed:
        pytest.skip(observed["status"])
    assert observed["D03_rhs_max_abs"] < 1e-10


def test_kinematic_symmetries():
    d = 0.13
    f = rhs("K06", t([0, 0, 0, 4, d, d]), t([0, 0, 0]))
    assert abs(f.dx[2]) < 1e-12
    torch.testing.assert_close(f.dx[1], t(4 * math.tan(d)))
    for key in ("V03", "V04"):
        x, u = example(key)
        x.zero_()
        u.zero_()
        u[0] = 0.014
        a = step(key, x, u, dt=0.005)
        b = step(key, x, u.reshape(-1, 2).flip(-1).reshape(-1), dt=0.005)
        torch.testing.assert_close(a.x[1], -b.x[1])
        assert a.x[1] > 0


def test_zero_slip_force_grad():
    x = t([0, 0, 0, 12, 0, 0, 37.5, 37.5, 37.5, 37.5])
    u = t([0] * 8)
    for kind in ("linear", "fiala", "magic"):
        a, b = linearize("W02", x, u, tire=kind)
        assert torch.isfinite(a).all() and torch.isfinite(b).all()


def test_braking_limit_and_guarded_failure():
    x = t([0, 0, 0, 12, 0, 0, 32, 32, 32, 32])
    y = rhs("W02", x, t([0] * 8), mu=t([0.8, 0.2, 0.8, 0.2]))
    torch.testing.assert_close(y.dx[5], t(3531.6 / 2500))
    assert not step("D03", x[:6], t([0, 0, 0]), mu=float("nan")).valid


def test_catalog_evidence():
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root / "catalog.json").read_text("utf8"))
    assert set(LAYOUT) <= set(e["id"] for e in catalog["entries"])
    assert len(set(e["id"] for e in catalog["entries"])) == len(catalog["entries"])


def test_low_speed_explicit_slip_guard():
    x = t([0, 0, 0, 5, 0, 0] + [5 / 0.32] * 4)
    u = t([0.02, 0.02] + [0] * 6)
    assert not step("W02", x, u, dt=0.02, substeps=10).valid
    refined = step("W02", x, u, dt=0.02, substeps=20)
    finer = step("W02", x, u, dt=0.02, substeps=40)
    assert refined.valid and not refined.saturated and finer.valid
    torch.testing.assert_close(refined.x, finer.x, rtol=1e-6, atol=1e-8)
