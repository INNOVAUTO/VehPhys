"""Offline evidence checks. These never import the optional Windows runtime."""
import json
import math
from pathlib import Path
import pytest


def load(name):
    return json.loads(Path('reports', name + '.json').read_text(encoding='utf8'))


def test_contact_sweep():
    runs = load('chrono06')['runs'] + load('chrono_rigid')['runs']
    assert len(runs) == 7
    for run in runs:
        assert len(run['samples']) == 41
        for i, (t, u, x, y, z, speed) in enumerate(run['samples']):
            assert t == pytest.approx(i / 20, abs=1e-9)
            assert u == pytest.approx(max(0, min(.6, (i/20-.5)*3)))
            assert all(map(math.isfinite, (x, y, z, speed)))
        assert run['wall_s'] > 0 and run['samples'][-1][2] > -3
        profile = run['min_height_by_x_m']
        assert len(profile) == 221
        if run['surface'] == 'SCM':
            assert -.2 < min(z for _, z in profile) < -.01
        else:
            assert all(abs(z) < 1e-8 for _, z in profile)
    assert sorted(r['dt'] for r in runs if r['surface']=='rigid') == [.000125,.00025,.0005,.001]


def test_dynamic_balance():
    s = load('chrono_rigid')['settling']
    weight = s['weight_N']
    assert weight == pytest.approx(s['body_weight_N'])
    assert s['samples'][-1][0] == pytest.approx(6)
    assert abs(s['mean_load_N'] - weight - s['momentum_rate_N']) / weight < 1e-6
