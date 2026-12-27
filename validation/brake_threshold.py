"""Exploratory pressure threshold model. Do not reuse these recordings as fresh tests."""
import json
from pathlib import Path
import numpy as np
import torch
from validation.measured import records, brake_rows, brake, stats
from validation.influence import compare
from vehphys import Params


def adjusted(rows,threshold):
    b=rows.copy()
    b[:,:,4]=np.maximum(0.,rows[:,:,4]-threshold)
    return b


def main():
    torch.set_num_threads(1)
    p=Params()
    rows=[brake_rows(f) for _,_,f in records()]
    fit=np.concatenate(rows[:4])
    v=fit[:,:25,2]
    demand=p.m*(fit[:,0,2]-fit[:,-1,2])/.5-p.drag*(v*abs(v)).mean(1)-p.m*p.g*p.rolling
    sweep=[]
    for threshold in range(11):
        signal=adjusted(fit,threshold)[:,:25,4].mean(1)
        k=max(0.,float(signal@demand/(signal@signal)))
        e=brake(adjusted(rows[4],threshold),k)
        sweep.append(dict(threshold=threshold,gain=k,validation=stats(e)))
    selected=min(sweep,key=lambda r:r['validation']['mae'])
    print(selected)
    test=rows[6]
    pred=brake(adjusted(test,selected['threshold']),selected['gain'])
    paired=compare(pred[:,None],brake(test,0.)[:,None])
    print(stats(pred),paired)
    Path('reports/brake_threshold.json').write_text(json.dumps(dict(
        sweep=sweep,selected=selected,record7=stats(pred),paired=paired),indent=2,allow_nan=False))


if __name__=='__main__':
    main()
