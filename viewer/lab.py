"""Generate the offline vehicle replay from a synchronized replay and archived metrics."""
import json
from pathlib import Path
import math
import torch
from vehphys import step, Params, LAYOUT
from vehphys.terrain import Road, road_rhs


def replay():
    p=Params()
    y,x=torch.meshgrid(torch.arange(-12.,14.,.25,dtype=torch.double),torch.arange(-6.,56.,.25,dtype=torch.double),indexing='ij')
    z=.025*x+.04*torch.sin(x*1.3)
    one=torch.ones_like(z)
    road=Road(z,.85*one,.3*one,0*one,(-6,-12),.25)
    q=x.new_tensor([0.,0.,0.,10.,0.,0.])
    ride=x.new_zeros(4)
    rows=[]
    for j in range(201):
        d=.035*math.sin(j*math.pi/100)
        u=x.new_tensor([d,d,0,0,0,0,0,0])
        out=road_rhs(road,'W01',q,u,p)
        assert out.valid
        aux=out.aux
        local=float(aux['height'][0]-.025*aux['sites'][0,0])
        rows.append(dict(t=j*.02,x=q.tolist(),angle=d,fy=aux['fy'].tolist(),sites=aux['sites'].tolist(),
                         height=aux['height'].tolist(),ride=ride.tolist(),zr=local))
        nxt=step('W01',q,u,dt=.02,substeps=2,road=road)
        suspension=step('V01',ride,q.new_tensor([local,0]),dt=.02,substeps=8)
        assert nxt.valid and suspension.valid
        q,ride=nxt.x,suspension.x
    return rows


def build():
    def read(k):
        return json.loads(Path('reports',k+'.json').read_text(encoding='utf8'))
    rows=replay()
    Path('reports/replay11.json').write_text(json.dumps(rows,allow_nan=False))
    data={k:read(k) for k in ['real07','grad08','driving09','world10','cards','replay11']}
    if __package__:
        from .english import cards
    else:
        from english import cards
    data['cards'] = cards(data['cards'].values())
    data['layouts']={k: [' '.join(v['states']), ' '.join(v['inputs'])] for k,v in read('chassis130')['layouts'].items()}
    data['gate']=[
        ['34 default layouts','API regression'],['23 legacy comparisons','Limited operating range'],
        ['Combined slip, normal load','Synthetic tests'],['Special vehicles','Ideal constraints'],['Terrain maps','Material approximations'],
        ['Chrono and LFDM','Grid convergence unconfirmed'],['7 recordings','Conditional D01 yaw replay'],
        ['Four backends','D01 example'],['Closed loop 14 cases','Includes lane departures'],['Three branches','Haul truck thermal model'],
        ['201 frames','One-way ride response'],['Local installation and regression','See acceptance notes']]
    data['params']=vars(Params())
    template=Path('viewer/lab.html').read_text(encoding='utf8')
    Path('lab.html').write_text(template.replace('__ARCHIVE__',json.dumps(data,allow_nan=False).replace('</','<\\/')),encoding='utf8')


if __name__=='__main__':
    build()
