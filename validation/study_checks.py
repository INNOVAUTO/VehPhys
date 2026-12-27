"""Check archived study splits and matched reference metrics."""
import json
from pathlib import Path

ROOT=Path('.')


def get(key):
    return json.loads((ROOT/'reports'/(key+'.json')).read_text(encoding='utf8'))


def verify():
    yaw,contact,world=get('yaw_residual'),get('shear_transfer'),get('capacity')
    ref=get('multifidelity')
    assert {r['file'] for r in yaw['tests']}=={6,7}
    assert yaw['best']==min((k for k in yaw['models'] if k!='constant'),key=lambda k:yaw['models'][k]['validation'])
    for r in yaw['tests']:
        assert abs(r['errors']['constant']-ref['tests'][r['file']-6]['rmse']['selected'])<1e-10
        assert r['windows']==ref['tests'][r['file']-6]['windows']
        assert all(q['candidate_rmse']==r['errors'][yaw['best']] for q in r['comparisons'])
    ids={r['test'] for r in contact}
    assert len(ids)==4
    for r in contact:
        assert set(r['train'])==ids-{r['test']}
        assert [c['mm'] for c in r['prefix']]==[5,10,15,20]
        assert all(c['bins']==40-c['mm'] for c in r['prefix'])
    assert len(get('density'))==12
    assert abs(world['gradient']-world['central_difference'])<1e-5
    print("Study splits and matched references verified.")


if __name__ == "__main__":
    verify()
