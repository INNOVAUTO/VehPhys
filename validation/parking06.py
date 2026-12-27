"""Factorial isolation of brake and driveline effects on the settling test."""
from validation.chrono06 import drive, engine, Path, json
import sys


if __name__ == '__main__':
    c, v, handles = engine()
    runs = []
    contact = '--contact' in sys.argv
    cases = ([(False, True, .00025), (False, False, .000125)] if contact else
             [(d, False, .00025) for d in (False, True)])
    for disconnect, nsc, dt in cases:
        for brake in ((0.,) if contact else (0., 1.)):
            s = drive(c, v, False, dt, static=True, disconnect=disconnect, brake=brake, nsc=nsc)
            f = s['mean_load_N']
            w = s['weight_N']
            s['relative_bias'] = abs(f-w)/w
            s['dynamic_residual'] = abs(f-w-s['momentum_rate_N'])/w
            s['tail_peak_speed'] = max(abs(row[-1]) for row in s['samples'] if row[0] > 4.4999)
            print({k:a for k,a in s.items() if k!='samples'}, flush=True)
            runs.append(s)
    output = 'contact06' if contact else 'parking06'
    Path('reports', output+'.json').write_text(json.dumps(runs, allow_nan=False, indent=1), encoding='utf8')
