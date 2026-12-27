"""Generate stage 04 demo. Open-loop tractor path and two trailer axle paths."""
from pathlib import Path
import json
import torch
from vehphys.articulated import chain, Trailer
from vehphys.loading import Axle,Load,static_loads


def route(h):
    joints=[Trailer(-.6,6.), Trailer(-1.,3.)]
    x=torch.tensor([0.,0.,0.,4.,.12,0.,0.],dtype=torch.float64)
    u=x.new_zeros(2)
    points=[]
    def rate(z):
        return chain(z,u,joints)[0]
    for i in range(round(8/h)+1):
        if i%round(.1/h)==0:
            points.append(chain(x,u,joints)[1].tolist())
        if i==round(8/h):
            break
        a=rate(x)
        b=rate(x+h*a/2)
        c=rate(x+h*b/2)
        d=rate(x+h*c)
        x=x+h*(a+2*b+2*c+d)/6
    return points


if __name__=="__main__":
    points=route(.025)
    coarse=route(.05)
    diff=max(abs(u-v) for frame,other in zip(points,coarse) for a,b in zip(frame,other)
             for u,v in zip(a,b))
    assert len(points)==len(coarse)==81 and diff<1e-5
    axles=[Axle("front",3,2,150000),Axle("R1",-1,2,210000,2),Axle("R2",-2,2,210000,2)]
    f=static_loads(axles,[Load(8000,0),Load(6000,-.5,.4)])
    Path("reports/fleet04.json").write_text(json.dumps(dict(dt=.1,paths=points,refinement=diff,loads=f)))
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="590" viewBox="0 0 900 590">',
           '<rect width="900" height="590" fill="#f5f8f8"/>',
           '<g font-family="sans-serif" fill="#193843"><text x="45" y="45" font-size="24">04  Double trailer turn · Axle center paths</text>',
           '<text x="45" y="75" font-size="16">Speed 4 m/s  Steering 0.12 rad  Markers every 2 s    Equal scales</text>']
    def project(p):
        return (250+15*p[0],465-15*p[1])
    for n,color in enumerate(("#006a68","#b04c10","#5a419d")):
        name=["Tractor","Trailer 1","Trailer 2"][n]
        parts.append(f'<text x="45" y="{115+30*n}" font-size="17" fill="{color}">{name}</text>')
        line=" ".join("%.2f,%.2f"%project(frame[n]) for frame in points)
        parts.append(f'<polyline points="{line}" stroke="{color}" stroke-width="3" fill="none"/>')
        for frame in points[::20]:
            x,y=project(frame[n])
            parts.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/>')
    parts.append('<path d="M45 518h75" stroke="#193843" stroke-width="3"/>'
                 '<text x="45" y="545">5 m</text><text x="200" y="545">Axle centers only, body outlines and clearance excluded. </text></g></svg>')
    Path("reports/fleet04.svg").write_text("".join(parts),encoding="utf8")
    print(diff,f)
