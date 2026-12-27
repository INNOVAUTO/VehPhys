"""Two formula-level checks against selected upstream files. Run as a module."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

from vehphys import rhs
from vehphys.core import tire_force

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "third_party" / "snapshots"
sys.path[:0] = [str(SHOTS / "td"), str(SHOTS / "apex" / "src")]


def check_kinematic():
    from torchdrivesim.kinematic import KinematicBicycle

    model = KinematicBicycle(max_acceleration=1., max_steering=1., dt=.02)
    states = torch.tensor([[0., 0., .3, speed] for speed in (-2., 4., 15.)], dtype=torch.float64)
    model.set_params(lr=states.new_full((3,), 1.6))
    max_abs = 0.
    for delta in (-.25, 0., .12):
        beta = math.atan(1.6 * math.tan(delta) / 2.8)
        model.set_state(states.clone())
        model.step(states.new_tensor([[0., beta]]).repeat(3, 1))
        rates = rhs("K02", states, states.new_tensor([[0., delta]]).repeat(3, 1))
        # Upstream updates speed first. At a=0 its Euler increment is h*rhs.
        max_abs = max(max_abs, float((model.get_state() - states - .02 * rates.dx).abs().max()))
    assert max_abs < 1e-10
    return max_abs


def check_magic():
    from apexsim.tire.models import PacejkaParameters
    from apexsim.tire.pacejka import magic_formula_lateral

    alpha = torch.linspace(-.25, .25, 101, dtype=torch.float64)
    error = 0.
    for capacity in (1600., 3600., 5200.):
        coeff = PacejkaParameters(B=40000 / (1.3*capacity), C=1.3, D=capacity, E=.4,
                                  reference_load=4000., load_sensitivity=0., min_mu_scale=.1)
        upstream = magic_formula_lateral(-alpha.numpy(), 4000., coeff)
        ours = tire_force(alpha, 40000., torch.full_like(alpha, capacity), "magic")
        error = max(error, float(np.abs(upstream-ours.numpy()).max()))
    assert error < 1e-9
    return error


if __name__ == "__main__":
    result = {"K02_euler_increment_max_abs": check_kinematic(),
              "T05_force_max_abs_N": check_magic()}
    print(result)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "extra_checks.json").write_text(
        json.dumps(result, indent=2)+"\n", encoding="utf8")
