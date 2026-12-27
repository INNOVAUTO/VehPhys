"""Retrospective comparisons on matched inputs. Lower RMSE is better."""
import json
import math
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'reports'


def compare(label, baseline, candidate, unit):
    b, c = map(lambda x: Decimal(str(x)), (baseline, candidate))
    if not (b.is_finite() and c.is_finite() and b > 0 and c >= 0):
        raise ValueError("Expected finite nonnegative errors and a positive baseline")
    return dict(comparison=label, unit=unit, baseline_rmse=baseline, candidate_rmse=candidate,
                reduction_percent=float(100*(b-c)/b), passed=bool(100*c < 95*b))


def assess():
    def read(name):
        return json.loads((ROOT / (name+'.json')).read_text(encoding='utf8'))
    rows = []
    records = read('measured')['records']
    trials = read('real07')['trials']
    for i in [6, 7]:
        trial, record = trials[i-1], records[i-1]
        assert trial['split'] == 'test' and trial['windows'] == record['yaw']['windows']
        error = record['yaw']['D01']['rmse']
        assert abs(error - trial['rmse']) < 1e-10
        rows.append(compare(f'D01 file {i} vs fixed 1:16 steering ratio', trial['nominal'], error, 'rad/s'))
    for key in ['coast','persistence']:
        rows.append(compare('L01 file 7 vs '+key, records[6][key]['rmse'], records[6]['braking']['rmse'], 'm/s'))
    for r in read('sand')['plate']:
        rows.append(compare(r['test']+' vs default parameters', r['default']['rmse_kPa'],
                            r['fit']['rmse_kPa'], 'kPa'))
        rows.append(compare(r['test']+' inverse vs default parameters', r['default']['inverse_rmse_mm'],
                            r['fit']['inverse_rmse_mm'], 'mm'))
    # Frozen 1.0 Soil parameters, stress in kPa and displacement in mm.
    for r in read('sand')['shear']:
        limit = 0.5 + 93 * math.tan(0.45)
        errors = [-limit * math.expm1(-j/30) - stress for j,stress in
                  zip(r['displacement_mm'],r['measured_kPa'],strict=True)]
        default = math.sqrt(math.fsum(x*x for x in errors)/len(errors))
        rows.append(compare(r['test']+' vs default parameters', default, r['rmse_kPa'], 'kPa'))
    return dict(rule='Relative RMSE reduction strictly greater than 5% for each comparison',
                scope='Retrospective, individual metrics only. No cross-vehicle acceptance.',
                comparisons=rows, unassessed=['File 6 braking: no windows',
                'D03: different speed inputs from D01',
                'Special vehicles: no matched field benchmark'])


if __name__ == '__main__':
    result = assess()
    (ROOT/'benchmarks.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    for item in result['comparisons']:
        print(item['comparison'], round(item['reduction_percent'], 3), item['passed'])
