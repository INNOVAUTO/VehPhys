"""Sensitivity of rigid-ground SMC to the fixed body's declared mass."""
from validation.chrono06 import drive, engine, json, Path

if __name__ == '__main__':
    c,v,handles = engine()
    rows = []
    for dt in (.00025, .000125):
        s = drive(c,v,False,dt,static=True,patch_mass=16*6*1*2400.)
        s['relative_bias'] = abs(s['mean_load_N']/s['weight_N']-1)
        s['tail_peak_speed'] = max(abs(z[-1]) for z in s['samples'] if z[0]>=4.4999)
        print({k:v for k,v in s.items() if k != 'samples'},flush=True)
        rows.append(s)
    Path('reports/mass06.json').write_text(json.dumps(rows,allow_nan=False,indent=1),encoding='utf8')
