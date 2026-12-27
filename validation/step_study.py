"""Deliberately probe raw W02 RHS without the public step-size guard."""

import json
from pathlib import Path

import torch
from vehphys import rhs


def sweep():
    cases = []
    for h in (0.002, 0.001, 0.0005, 0.00025):
        x = torch.tensor([0.0, 0.0, 0.0, 5.0, 0.0, 0.0] + [5 / 0.32] * 4, dtype=torch.float64)
        u = torch.tensor([0.02, 0.02, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=x.dtype)
        peaks = []
        hits = 0
        for _ in range(round(0.4 / h)):
            a = rhs("W02", x, u, mu=0.9)
            b = rhs("W02", x + a.dx * h / 2, u, mu=0.9)
            c = rhs("W02", x + b.dx * h / 2, u, mu=0.9)
            d = rhs("W02", x + c.dx * h, u, mu=0.9)
            x = x + (a.dx + 2 * b.dx + 2 * c.dx + d.dx) * (h / 6)
            hits += int(any(bool(k.aux["saturated"]) for k in (a, b, c, d)))
            peaks.append(float(a.aux["kappa"].abs().max()))
        cases.append(
            dict(
                h_ms=h * 1000,
                substeps=len(peaks),
                saturation_hits=hits,
                max_abs_slip=max(peaks),
                yaw_rate=float(x[5]),
                w_fl=float(x[6]),
            )
        )
    return cases


if __name__ == "__main__":
    data = sweep()
    dest = Path(__file__).resolve().parents[1] / "reports"
    dest.mkdir(exist_ok=True)
    (dest / "step_study.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    print(data)
