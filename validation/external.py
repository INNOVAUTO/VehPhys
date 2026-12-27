"""Pinned, opt-in comparison adapters. No package installation or network."""

from pathlib import Path
from types import SimpleNamespace
from importlib import import_module
from zipfile import ZipFile
import hashlib
import json
import sys

import numpy as np
import torch
import yaml

from vehphys import Params, rhs, step

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "third_party"
LOCK = json.loads((VENDOR / "sources.json").read_text(encoding="utf8"))


def wheel(prefix):
    file = next(file for file in LOCK if file.startswith(prefix))
    path = (VENDOR if LOCK[file]["bundled"] else ROOT / ".local_refs") / file
    if hashlib.sha256(path.read_bytes()).hexdigest() != LOCK[file]["sha256"]:
        raise RuntimeError(f"package mismatch {file}")
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    return path


def cr_parameters(vehicle_id=2):
    # The selected upstream RHS routines only need attribute access.
    def unpack(d):
        if isinstance(d, dict):
            return SimpleNamespace(**{k: unpack(v) for k, v in d.items()})
        # Upstream YAML contains scientific notation without an exponent sign.
        if isinstance(d, str):
            try:
                return float(d)
            except ValueError:
                pass
        return d

    with ZipFile(wheel("commonroad_vehicle")) as z:

        def load(tag):
            return yaml.safe_load(z.read(f"vehiclemodels/parameters/parameters_{tag}.yaml"))

        values = {**load(f"vehicle{vehicle_id}"), **load("tire")}
    return unpack(values)


def cr_rhs(kind, x, u, p, *extra):
    if kind not in ("ks", "kst", "st", "std", "mb", "linearized"):
        raise ValueError(kind)
    name = "vehicle_dynamics_" + kind
    fn = getattr(import_module("vehiclemodels." + name), name)
    return np.asarray(fn(list(x), list(u), p, *extra), float)


def rk4(fn, x, dt):
    k1 = fn(x)
    k2 = fn(x + dt * k1 / 2)
    k3 = fn(x + dt * k2 / 2)
    k4 = fn(x + dt * k3)
    return x + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6


def check_cr():
    p = cr_parameters()
    from vehiclemodels.init_std import init_std
    from vehiclemodels.init_mb import init_mb

    core = [0.0, 0.0, 0.02, 12.0, 0.1, 0.03, 0.01]
    dims = {}
    for name, state in [("st", core), ("std", init_std(core, p)), ("mb", init_mb(core, p))]:
        y = cr_rhs(name, state, [0.01, 0.1], p)
        assert len(y) == len(state) and np.isfinite(y).all()
        dims[name] = len(y)
    ref = (np.array([0.0, 10.0, 20.0]), np.array([0.0, 0.0, 0.0]))
    out = cr_rhs(
        "linearized",
        [5.0, 12.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [-2 * p.longitudinal.j_dot_max, -2 * p.steering.kappa_dot_dot_max],
        p,
        *ref,
    )
    dims["linearized"] = len(out)
    assert np.isfinite(out).all()
    errors = {}
    for name, key, vid in (("ks", "K03", 2), ("kst", "A01", 4)):
        q = cr_parameters(vid)
        params = Params(a=q.a, b=q.b, trailer=q.trailer.l_wb if vid == 4 else 8.1)
        mapper = [0, 1, 4, 3, 2] + ([5] if vid == 4 else [])
        sign = np.ones(len(mapper))
        if vid == 4:
            sign[5] = -1  # CommonRoad alpha = trailer heading minus tractor heading.
        maximum = 0.0
        for v in ([4.0, -1.0] if vid == 4 else [4.0, -1.0, 12.0]):
            x = np.array([0.1, 0.2, 0.05, v, 0.12] + ([0.03] if vid == 4 else []))
            ours = torch.as_tensor(x[mapper] * sign)
            for i in range(40):
                u = [0.04 * np.cos(i / 8), 0.2 * np.sin(i / 7)]
                x = rk4(lambda y: cr_rhs(name, y, u, q), x, 0.02)
                result = step(
                    key,
                    ours,
                    torch.tensor(u[::-1], dtype=ours.dtype),
                    params,
                    dt=0.02,
                    substeps=1,
                )
                assert bool(result.valid)
                ours = result.x
                maximum = max(maximum, float(abs(ours.numpy() - x[mapper] * sign).max()))
        errors[key] = maximum
        dims[name] = len(mapper)
        assert maximum < 1e-10
    return dict(
        dimensions=dims,
        trajectory_max_abs=errors,
        linearized_negative_limit_input=[
            -2 * p.longitudinal.j_dot_max,
            -2 * p.steering.kappa_dot_dot_max,
        ],
        linearized_observed=[float(out[3]), float(out[7])],
    )


def vds_model(dof):
    wheel("vehicle_dynamics_sim")
    import vdsim.models.vehicle as lib
    from vdsim.models.tires import LinearTireParams

    params = dict(g=9.81, m=1500.0, lf=1.2, lr=1.6, r=0.32, iz=2500.0, ra=1.225, s=2.0, cx=0.0)
    if dof != 2:
        params.update(h=0.5, L1=0.8, L2=0.8, ir=1.4)
    if dof == 10:
        params.update(
            ms=1340.0,
            ix=620.0,
            iy=2100.0,
            **{f"ks{i}": 22000.0 for i in range(1, 5)},
            **{f"ds{i}": 1600.0 for i in range(1, 5)},
        )
    vehicle = getattr(lib, f"VehiclePhysicalParams{dof}DOF")(**params)
    cfg = getattr(lib, f"VehicleConfig{dof}DOF")(
        vehicle, *[LinearTireParams(Cx=100000.0, Cy=40000.0) for _ in range(4)]
    )
    return getattr(lib, f"DOF{dof}")(cfg)


def check_vds():
    try:
        path = wheel("vehicle_dynamics_sim")
    except FileNotFoundError:
        return {"status": "optional wheel absent"}
    dims = {}
    for dof in (7, 10):
        model = vds_model(dof)
        x = np.zeros(model.n_states)
        x[1] = 12.0
        x[-4:] = 12 / 0.32
        y, _ = model.get_dx__dt(x, np.zeros(6))
        assert np.isfinite(y).all() and len(y) == len(x)
        dims[str(dof)] = len(y)
    car = vds_model(2)
    dims["2"] = car.n_states
    maximum = 0.0
    for speed in (5.0, 15.0, 25.0):
        for delta in (-0.025, 0.0, 0.025):
            x = np.array([2.0, speed, 3.0, 0.01, 0.1, 0.015])
            torques = [32.0, 32.0, -16.0, -16.0, delta, 0.0]
            ref, _ = car.get_dx__dt(x, np.asarray(torques))
            order = [0, 2, 4, 1, 3, 5]
            y = rhs(
                "D03",
                torch.as_tensor(x[order]),
                torch.tensor([delta, 200.0, -100.0], dtype=torch.float64),
            )
            assert bool(y.valid) and not bool(y.aux["saturated"])
            maximum = max(maximum, float(abs(y.dx.numpy() - np.asarray(ref)[order]).max()))
    assert maximum < 1e-10
    with ZipFile(path) as z:
        backends = any(name.startswith("vdsim/backends/") for name in z.namelist())
    return dict(dimensions=dims, has_backends_dir=backends, D03_rhs_max_abs=maximum)


def check_whipple():
    from third_party.dtk.bicycle import benchmark_matrices, benchmark_state_space

    mats = benchmark_matrices()
    from vehphys.components import whipple

    x = torch.tensor([0.03, 0.01, 0.02, -0.04], dtype=torch.float64)
    u = torch.tensor([0.1, -0.1], dtype=x.dtype)
    maximum = 0.0
    modes = {}
    for speed in (2.0, 4.0, 5.0, 6.0, 9.0):
        A, B = benchmark_state_space(*mats, speed, 9.81)
        test = whipple(x, u, speed, [torch.as_tensor(m) for m in mats])
        maximum = max(
            maximum, float(np.max(np.abs(A @ x.numpy() + B @ u.numpy() - test.numpy())))
        )
        modes[str(speed)] = float(np.linalg.eigvals(A).real.max())
    assert maximum < 1e-10
    return dict(rhs_max_abs=maximum, max_real_eigenvalue=modes)


if __name__ == "__main__":
    print(
        json.dumps(
            {"commonroad": check_cr(), "vdsim": check_vds(), "whipple": check_whipple()},
            indent=2,
        )
    )
