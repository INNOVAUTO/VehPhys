import json
from validation.benchmarks import ROOT, assess, compare


def test_strict_threshold():
    for value, expected in [(0.09499,True), (0.095,False), (0.09501,False), (0.12,False)]:
        assert compare('threshold',0.1,value,'m/s')['passed'] is expected


def test_archived_decisions():
    import pytest
    archived = json.loads((ROOT/'benchmarks.json').read_text())
    for a,b in zip(assess()['comparisons'], archived['comparisons'], strict=True):
        assert a['comparison'] == b['comparison']
        assert a['passed'] == b['passed']
        assert a['reduction_percent'] == pytest.approx(b['reduction_percent'], abs=1e-10)


def test_matched_yaw_reference():
    replay = json.loads((ROOT/'measured.json').read_text())['records']
    report = json.loads((ROOT/'yaw_baseline.json').read_text())
    assert report['train'] == [1,2,3,4]
    assert [r['file'] for r in report['results']] == [6,7]
    for row in report['results']:
        y = replay[row['file']-1]['yaw']
        assert row['windows'] == y['windows']
        assert abs(row['candidate_rmse']-y['D01']['rmse']) < 1e-10
        assert 0 < row['wins'] < row['windows']
        assert compare('yaw',row['baseline_rmse'],row['candidate_rmse'],'rad/s')['passed']
