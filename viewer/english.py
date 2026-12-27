"""Build English views while retaining the original catalog for reproducibility."""
import csv
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def table(name):
    with (ROOT / 'docs' / (name+'_scope.csv')).open(encoding='utf8') as stream:
        return {r['id']: r for r in csv.DictReader(stream, delimiter=';')}


def cards(entries, local=None):
    if local is None:
        local = json.loads((ROOT/'reports/evidence.json').read_text(encoding='utf8'))['local']
    scope = table('model')
    current = json.loads((ROOT/'reports/chassis130.json').read_text())['layouts']
    assert set(current)=={k for k,v in scope.items() if v['release']=='Step'}
    groups = {'GK':'Geometry and kinematics', 'LDW':'Longitudinal and lateral dynamics',
              'AB':'Special vehicles', 'T':'Tires and contact', 'V':'Ride and multibody dynamics',
              'N':'Learning and surrogate models'}
    result = {}
    for r in entries:
        k = r['id']
        a, v = scope[k], local.get(k, {})
        if k in current:
            layout=current[k]
            v=dict(nx=len(layout['states']),nu=len(layout['inputs']),
                   states=' '.join(layout['states']),inputs=' '.join(layout['inputs']))
        grad = dict(zip(('光滑','分段','隐式','事件','外部'),
                        ('Smooth','Piecewise','Implicit','Event-driven','External')))[r['grad']]
        result[k] = dict(id=k, name=a['model'], refs=r['refs'],
                         group=next(g for prefix,g in groups.items() if k[0] in prefix),
                         dof=f"{v['nx']} states and {v['nu']} inputs" if v else a['release'],
                         states=v.get('states','Outside the registered state layouts'),
                         inputs=v.get('inputs',a['implementation']), boundary=a['scope_and_limit'],
                         grad=grad+' (design)', status=a['release'], implementation=a['implementation'])
    return result


def localize(data):
    c, sc = data['catalog'], data['sc']
    entries = cards(c['entries'], data['e']['local'])
    refs = {k:dict(title=urlparse(v['url']).netloc, url=v['url']) for k,v in c['references'].items()}
    data['catalog'] = dict(entries=list(entries.values()), references=refs)
    data['audit'] = {k:dict(status=v['status'],decision=v['implementation'],check='Original status: '+a['v1'],
                            refs=data['audit'][k]['refs']) for k,a in table('model').items() for v in [entries[k]]}
    groups = dict(P='Paved roads', H='Ports and freight terminals', M='Mining',
                  I='Polar and frozen terrain', F='Natural terrain', X='Planetary surfaces')
    profiles = []
    scenarios = table('scenario')
    for s in sc['profiles']:
        k = s['id']
        a = scenarios[k]
        profiles.append(dict(id=k, group=groups[k[0]], name=a['scenario'],objective=a['scenario'],
                             features=[a['current_evidence']],requires=s['requires'],
                             candidate_components=s['candidate_components'], checks=['Open requirement'],
                             test=a['remaining_gap'], refs=s['refs']))
    caps = {k:k.replace('_',' ') for k in sc['capabilities']}
    caps.update(variable_g='variable gravity', spin='wheel rotation', road_3d='3D road geometry')
    data['sc'] = dict(profiles=profiles, capabilities=caps, design_targets=sc['design_targets'])
