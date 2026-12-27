import json
from pathlib import Path
import numpy as np
import pytest
from validation.matched06 import run


def test_changing_input():
    case = run(15., dt=.02, repeats=1)
    assert max(case['max_abs']) < 1e-9
    assert np.abs(np.asarray(case['traces']['ST'])[:, 1]).max() > .1


def test_archived_paths():
    cases = json.loads(Path('reports/matched06.json').read_text())['cases']
    assert [c['speed'] for c in cases] == [5,15,25]
    for c in cases:
        st, d = [np.asarray(c['traces'][k]) for k in ('ST','D01')]
        assert st.shape == d.shape == (200,6)
        assert np.isfinite(st).all() and np.isfinite(d).all()
        np.testing.assert_allclose(st, d, atol=1e-9, rtol=0)
        np.testing.assert_allclose(st[:,5], np.cumsum(c['rates'])*c['dt'], atol=1e-12)
        for cost in c['costs'].values():
            assert np.median(cost['raw_ms']) == cost['median_ms'] > 0


def test_settling_factors():
    runs = json.loads(Path('reports/parking06.json').read_text())
    assert {(s['disconnect'],s['brake']) for s in runs} == {(d,b) for d in (False,True) for b in (0,1)}
    extra = json.loads(Path('reports/contact06.json').read_text())
    assert {s['method'] for s in extra} == {'SMC','NSC'}
    for s in runs + extra:
        w = s['weight_N']
        assert abs(s['mean_load_N'] - w - s['momentum_rate_N']) / w < 1e-6
        assert s['relative_bias'] == pytest.approx(abs(s['mean_load_N'] - w) / w)
        assert s['load_std_N'] > 0
