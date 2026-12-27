"""Generate the machine-readable evidence consumed by the design viewer."""

import json
from pathlib import Path
import platform
import torch
import numpy as np
from .external import check_cr, check_whipple, check_vds
from vehphys import LAYOUT, Params, rhs, step, rollout, linearize


def example(name, device="cpu"):
    s, a = LAYOUT[name]
    x = torch.linspace(0.01, 0.06, len(s.split()), device=device, dtype=torch.float64)
    u = torch.linspace(0.03, 0.08, len(a.split()), device=device, dtype=torch.float64)
    for i, k in enumerate(s.split()):
        if k in ("vR", "v", "vx", "V"):
            x[i] = 12.0
        if k in ("wf", "wr", "wFL", "wFR", "wRL", "wRR", "omega"):
            x[i] = 37.6
    if name in ("D01", "D02"):
        u[1] = 12.0
    if name == "D04":
        x[4] = 0.003
    return x, u


def check_local(name):
    x, u = example(name)
    dx = torch.linspace(-0.1, 0.4, x.numel(), dtype=x.dtype)
    du = torch.linspace(0.7, -0.3, u.numel(), dtype=x.dtype)
    cfg = dict(dt=0.002, substeps=1)
    A, B = linearize(name, x, u, **cfg)
    ad = A @ dx + B @ du

    def rate(h):
        y = step(name, x + h * dx, u + h * du, **cfg)
        assert y.valid and not y.saturated, name
        return y.x

    errs = []
    for h in (1e-4, 1e-5, 1e-6, 1e-7):
        fd = (rate(h) - rate(-h)) / (2 * h)
        errs.append(float((fd - ad).norm() / ad.norm().clamp_min(1.0)))
    assert min(max(a, b) for a, b in zip(errs, errs[1:])) < 1e-5, (name, errs)
    xx, uu = x.repeat(3, 1), u.repeat(3, 1)
    y = step(name, xx, uu, **cfg)
    assert y.valid.all()
    torch.testing.assert_close(y.x[1], rate(0))
    return {
        "nx": len(x),
        "nu": len(u),
        "states": LAYOUT[name][0],
        "inputs": LAYOUT[name][1],
        "errors": errs,
        "point": x.tolist(),
        "action": u.tolist(),
    }


def cuda_check():
    if not torch.cuda.is_available():
        return {"tested": False}
    data = {}
    for name in ("K03", "D01", "D03", "W02"):
        x, u = example(name)

        def one(device):
            xs = x.repeat(16, 1).to(device).requires_grad_()
            us = u.repeat(16, 1).to(device)
            y = step(name, xs, us, dt=0.005, substeps=2)
            assert bool(y.valid.all())
            (grad,) = torch.autograd.grad(y.x.square().sum(), xs)
            return torch.cat((y.x, grad), -1).cpu()

        cpu, gpu = one("cpu"), one("cuda")
        torch.testing.assert_close(cpu, gpu, rtol=1e-8, atol=1e-9)
        data[name] = float((cpu - gpu).abs().max().detach())
    return {"tested": True, "device": torch.cuda.get_device_name(0), "max_abs": data}


def identify():
    # Synthetic, measured longitudinal speed. Recover one parameter only.
    t = torch.arange(160, dtype=torch.float64) * 0.01
    U = torch.tensor([7.0, 11.0, 16.0, 21.0], dtype=t.dtype).expand(len(t), 4)
    delta = 0.022 * torch.sin(t[:, None] * 4.0) + 0.014 * torch.cos(t[:, None] * 7.1)
    actions = torch.stack((delta.expand_as(U), U), -1)
    x0 = torch.zeros((4, 2), dtype=t.dtype)

    def outputs(stiffness):
        # Closed-form ZOH via matrix exponential, independently checked against RK4.
        p = Params(cf=stiffness)
        v = U[0]
        z = torch.zeros_like(v)
        row0 = torch.stack(
            (
                -(p.cf + p.cr) / (p.m * v),
                (p.b * p.cr - p.a * p.cf) / (p.m * v) - v,
                z + p.cf / p.m,
            ),
            -1,
        )
        row1 = torch.stack(
            (
                (p.b * p.cr - p.a * p.cf) / (p.iz * v),
                -(p.a**2 * p.cf + p.b**2 * p.cr) / (p.iz * v),
                z + p.a * p.cf / p.iz,
            ),
            -1,
        )
        F = torch.matrix_exp(0.01 * torch.stack((row0, row1, torch.zeros_like(row0)), -2))
        x = x0
        out = []
        for action in actions:
            x = (F[:, :2] @ torch.cat((x, action[:, :1]), -1).unsqueeze(-1)).squeeze(-1)
            out.append(x)
        return torch.stack(out)

    target = rollout("D01", x0, actions, Params(cf=76000.0), dt=0.01, substeps=2)
    assert target.valid.all()
    y = target.x[1:]
    error = float((outputs(76000.0) - y).abs().max())
    assert error < 1e-6
    z = torch.tensor(0.55, dtype=t.dtype, requires_grad=True)
    opt = torch.optim.LBFGS(
        [z], max_iter=18, line_search_fn="strong_wolfe", tolerance_grad=1e-11
    )

    def closure():
        opt.zero_grad()
        loss = 1e3 * (outputs(z * 1e5)[:, :3] - y[:, :3]).square().mean()
        loss.backward()
        return loss

    opt.step(closure)
    fitted = float(z.detach()) * 1e5
    hold = (outputs(fitted)[:, 3] - y[:, 3]).square().mean(0).sqrt()
    assert abs(fitted - 76000) < 5
    return dict(
        target=76000,
        initial=55000,
        fitted=fitted,
        holdout_m_s=21.0,
        holdout_rmse_vy_r=hold.tolist(),
        rk4_vs_exp_max_abs=error,
    )


def run_scenarios():
    # Same small step on front wheels. Hold speed only for the linear and geometric baselines.
    tracks = []
    for speed in (5.0, 15.0, 25.0):
        for angle in (0.02, 0.04):
            for friction in (0.35, 0.9):
                inputs = {
                    "K03": [0.0, 0.0],
                    "D01": [angle, speed],
                    "D03": [angle, 0.0, 0.0],
                    "W02": [angle, angle, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                }
                state = [0.0, 0.0, 0.0, speed, 0.0, 0.0]
                states = {
                    "K03": [*state[:4], angle],
                    "D01": [0.0, 0.0],
                    "D03": state,
                    "W02": state + [speed / 0.32] * 4,
                }
                tracks.append((speed, angle, friction, states, inputs))
    fixed = [dict(speed=v, angle=d, mu=mu, models={}) for v, d, mu, _, _ in tracks]
    for name, sub in [("K03", 1), ("D01", 1), ("D03", 2), ("W02", 20)]:
        x = torch.tensor([r[3][name] for r in tracks], dtype=torch.float64)
        u = torch.tensor([r[4][name] for r in tracks], dtype=x.dtype).repeat(100, 1, 1)
        mu = torch.tensor([[r[2]] for r in tracks], dtype=x.dtype)
        out = rollout(name, x, u, dt=0.02, substeps=sub, mu=mu)
        assert out.valid.all(), name
        yaw = x[:, 3] * x[:, 4].tan() / 2.8 if name == "K03" else None
        for i, rec in enumerate(fixed):
            series = (
                yaw[i].expand(101) if name == "K03" else out.x[:, i, 1 if name == "D01" else 5]
            )
            rec["models"][name] = {
                "yaw_rate": [round(float(v), 7) for v in series],
                "saturation_steps": (
                    int(out.saturated[:, i].sum()) if name in ("D03", "W02") else None
                ),
            }
    return fixed


def main():
    torch.set_num_threads(1)
    evidence = {
        "version": "0.1",
        "python": platform.python_version(),
        "torch": str(torch.__version__),
        "local": {name: check_local(name) for name in LAYOUT},
        "gpu": cuda_check(),
        "cr": check_cr(),
        "whipple": check_whipple(),
        "vds": check_vds(),
        "identification": identify(),
        "tracks": run_scenarios(),
    }
    dest = Path(__file__).resolve().parents[1] / "reports"
    dest.mkdir(exist_ok=True)
    (dest / "evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
    )
    print({k: v for k, v in evidence.items() if k not in ("local", "tracks")})
    print(len(evidence["local"]), "models,", len(evidence["tracks"]), "driving cases")


if __name__ == "__main__":
    main()
