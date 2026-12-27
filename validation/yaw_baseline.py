"""Matched linearized kinematic reference fitted on the four training files."""
import json
from pathlib import Path
import numpy as np
import torch
from vehphys import Params, step
from vehphys.calibration import revsted_command
from validation.measured import records, windows
from validation.benchmarks import compare


def design(z):
    # Predict the endpoint yaw rate from the preceding held input.
    v = z[:,25:-1,2]
    theta = np.deg2rad(z[:,25:-1,1])
    return np.stack((v*theta,v),axis=-1)/(Params().a+Params().b), np.deg2rad(z[:,26:,3])


def main():
    torch.set_num_threads(1)
    gram, rhs = np.zeros((2,2)), np.zeros(2)
    output = []
    for i,split,frame in records():
        z = windows(frame)
        a,y = design(z)
        if split=='fit':
            m = a.reshape(-1,2)
            gram += m.T@m
            rhs += m.T@y.ravel()
            continue
        if split!='test':
            continue
        coefficients = np.linalg.solve(gram,rhs)
        state = torch.zeros((len(z),2),dtype=torch.double)
        rates = []
        for j in range(100):
            command = revsted_command(torch.from_numpy(np.deg2rad(z[:,j,1])),torch.from_numpy(z[:,j,2]))
            out = step('D01',state,command,dt=.02,substeps=1)
            assert out.valid.all()
            state = out.x
            rates.append(state[:,1].numpy())
        kin = ((a@coefficients-y)**2).mean(1)
        dyn = ((np.array(rates).T[:,25:]-y)**2).mean(1)
        row = compare(f'D01 vs fitted small-angle kinematics, file {i}',float(np.sqrt(kin.mean())),
                      float(np.sqrt(dyn.mean())),'rad/s')
        row.update(file=i, windows=len(z), wins=int((dyn<kin).sum()))
        print(row,flush=True)
        output.append(row)
    assert len(output)==2
    Path('reports/yaw_baseline.json').write_text(json.dumps(dict(gain_offset=coefficients.tolist(),
        train=[1,2,3,4],results=output),indent=2,allow_nan=False))


if __name__=='__main__':
    main()
