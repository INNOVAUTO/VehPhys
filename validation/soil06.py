"""Compare the monotonic virgin-soil branch with a prescribed cylinder."""
from pathlib import Path
import json
import numpy as np
import torch
from vehphys.soil import Soil, initial, deform


def compare(data):
    b, r = data['width'], data['radius']
    soil = Soil(kc=0., kphi=data['kphi'], width=b, exponent=data['n'], cohesion=0.,
                phi=np.pi/6, shear_length=.01)
    x, w = np.polynomial.legendre.leggauss(96)
    def integrate(z):
        depth = np.clip(np.asarray(z), 0, r)[:, None]
        half = np.sqrt(depth*(2*r-depth))
        sink = np.maximum(0, depth + np.sqrt(r*r-(x*half)**2)-r)
        pressure = torch.from_numpy(soil.kphi*sink**soil.exponent)
        state = initial(pressure)
        recovered = deform(state,pressure,torch.zeros_like(state.shear),soil).depth
        np.testing.assert_allclose(recovered.numpy(),sink,rtol=0,atol=1e-14)
        return (b*half[:,0]*(pressure.numpy()@w)).tolist()
    results = []
    for grid in data['grids']:
        z, center, force = np.array(grid['samples']).T
        exact = integrate(z)
        actual = integrate(center)
        results.append(dict(grid_m=grid['spacing'],command_m=z.tolist(),center_m=center.tolist(),
                     scm_N=force.tolist(),ideal_N=exact,center_adjusted_N=actual,
                     endpoint_bias=force[-1]/exact[-1]-1,
                     center_adjusted_bias=force[-1]/actual[-1]-1))
    return results


if __name__ == '__main__':
    result = compare(json.loads(Path('reports/rig06.json').read_text()))
    for s in result:
        print(s['grid_m'],s['ideal_N'][-1],s['center_adjusted_N'][-1],
              s['endpoint_bias'],s['center_adjusted_bias'])
    Path('reports/soil06.json').write_text(json.dumps(result,allow_nan=False,indent=1),encoding='utf8')
