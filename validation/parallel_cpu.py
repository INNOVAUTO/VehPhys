"""Run independent road and steering cases in CPU workers with bounded inner parallelism."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, get_ident

import torch

from vehphys import get_model
from vehphys.terrain_ext import test_road as make_road


def case(i, barrier=None):
    if barrier is not None:
        barrier.wait(timeout=60)
    x = torch.zeros(4, dtype=torch.float64)
    road = make_road(x, "plane", slope=.01 * i, bank=-.04)
    assert road.height.shape == (129, 257)
    assert (road.dry == .85).all() and (road.wet == .38).all()
    model = get_model("D08")
    u = x.new_tensor([.005 * (i + 1), 12.], requires_grad=True)
    trace = model.rollout(x, u.repeat(20, 1), dt=.01)
    assert trace.valid.all()
    grad, = torch.autograd.grad(trace.x[-1, 2], u)
    assert torch.isfinite(grad).all() and grad[0].abs() > 0
    return get_ident(), road.height, trace.x.detach(), grad


def verify(workers=4):
    if torch.get_num_threads() != 1:
        raise RuntimeError("Set OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1 before starting Python.")
    serial = [case(i) for i in range(workers)]
    barrier = Barrier(workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(case, i, barrier) for i in range(workers)]
        results = [job.result() for job in jobs]
    assert len({row[0] for row in results}) == workers
    for expected, actual in zip(serial, results):
        for a, b in zip(expected[1:], actual[1:]):
            torch.testing.assert_close(a, b, rtol=0, atol=0)
    print(f"{workers} concurrent CPU workers matched serial terrain grids, states and gradients exactly.")


if __name__ == "__main__":
    verify()
