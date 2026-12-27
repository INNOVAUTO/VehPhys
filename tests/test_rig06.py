import json
from pathlib import Path
import numpy as np
import pytest
from validation.soil06 import compare


def report(tag):
    return json.loads(Path('reports',tag+'06.json').read_text())


def test_mass_sensitivity():
    runs = report('mass')
    assert [r['dt'] for r in runs] == [.00025,.000125]
    for r in runs:
        assert r['patch_mass'] == 230400
        assert r['weight_N'] == pytest.approx(2573.138*9.81)
        assert abs(r['mean_load_N']/r['weight_N']-1) < .001
        assert r['load_std_N']/r['weight_N'] < .001
        assert abs(r['mean_load_N']-r['weight_N']-r['momentum_rate_N']) < 1e-6
    assert report('parking')[0]['relative_bias'] > .001


def test_static_isolation():
    rigs = report('rig')['static']
    assert len(rigs) == 12
    spheres = [r for r in rigs if r['shape']=='sphere' and r['patch_mass']==38400]
    assert len(spheres) == 2
    assert all(r['bias']<.001 and r['peak_speed']<1e-5 for r in spheres)


def test_soil_pressure_and_force():
    data = report('rig')
    reference = compare(data)
    assert [r['grid_m'] for r in reference] == [.02,.01,.005]
    for a, b in zip(reference, report('soil'), strict=True):
        for k in a:
            np.testing.assert_allclose(a[k], b[k], rtol=1e-10, atol=1e-10)
        assert a['ideal_N'][0] == 0
        assert np.min(np.diff(a['scm_N'])) >= -1e-8
        assert a['ideal_N'][-1] == pytest.approx(3647.37, abs=.01)
        assert a['center_m'][-1] > a['command_m'][-1]
