"""Matched steering-rate input, ST versus augmented D01, one trajectory per call."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter
import numpy as np
import torch
from vehphys import rhs
from validation.external import cr_parameters, cr_rhs, rk4
from validation.fidelity import matched


def run(speed, dt=.01, repeats=3):
    p = cr_parameters(2)
    cfg = matched(p)
    rates = np.repeat([.08, -.08, -.08, .08], round(.5/dt))
    def st():
        x = np.array([0., 0., 0., speed, 0., 0., 0.])
        rows = []
        for rate in rates:
            x = rk4(lambda z: cr_rhs('st', z, [rate, 0.], p), x, dt)
            rows.append([x[0], x[1], x[4], x[5], speed*x[6], x[2]])
        return np.array(rows)

    def d01():
        x = torch.zeros(6, dtype=torch.float64)
        u = x.new_tensor(speed)
        rows = []
        def derivative(z, rate):
            heading = z[2]+z[4]/u
            d = rhs('D01', z[[4, 3]], torch.stack((z[5], u)), cfg)
            if not d.valid:
                raise ValueError('outside D01 envelope')
            return torch.stack((u*heading.cos(), u*heading.sin(), z[3], d.dx[1], d.dx[0], rate))
        for rate in torch.as_tensor(rates):
            x = rk4(lambda z: derivative(z, rate), x, dt)
            rows.append(x)
        return torch.stack(rows).numpy()

    costs = {}
    traces = {}
    for name, fn in [('ST', st), ('D01', d01)]:
        fn()
        ms = []
        for _ in range(repeats):
            start = perf_counter()
            trace = fn()
            ms.append((perf_counter()-start)*1000)
        costs[name] = dict(median_ms=median(ms), raw_ms=ms)
        traces[name] = trace
    err = np.abs(traces['ST']-traces['D01']).max(axis=0)
    np.testing.assert_allclose(err, 0., rtol=0, atol=1e-9)
    return dict(speed=speed, dt=dt, rates=rates.tolist(), costs=costs, max_abs=err.tolist(),
                traces={k:v.tolist() for k,v in traces.items()})


if __name__ == '__main__':
    torch.set_num_threads(1)
    with torch.no_grad():
        cases = [run(v) for v in (5., 15., 25.)]
    for case in cases:
        print(case['speed'],case['max_abs'],[a['median_ms'] for a in case['costs'].values()])
    Path('reports/matched06.json').write_text(json.dumps(dict(
        columns=['x_m','y_m','yaw_rad','r_rad_s','vy_approx_m_s','delta_rad'], cases=cases),
        allow_nan=False), encoding='utf8')
