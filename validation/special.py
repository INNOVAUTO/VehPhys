"""Build the stage 04 report with synthetic and reconstructed reference cases."""
from math import atan2, degrees, hypot, sin, cos, tan
from pathlib import Path
import json
from vehphys.special import (port,mine,tractor,rocker,lean,track_motion,rocker_side,
                             path,mine_load,footprint,wheel_commands)
from vehphys.loading import Load,static_loads


def check():
    cases={}
    for vehicle,twist in [(port(),(2.,.3,.20)),(mine(),(3.,0.,.12)),
                          (tractor(),(1.6,0.,-.20)),(rocker(),(.3,0.,.1))]:
        outlines,bound=path(vehicle,*twist)
        commands=wheel_commands(vehicle,*twist)
        assert len(outlines)==81 and len(commands)==2*len(vehicle.axles)
        for rect in outlines:
            ds=[hypot(x-u,y-v) for (x,y),(u,v) in zip(rect,rect[1:])]
            assert abs(ds[0]-sum(vehicle.box[:2]))<1e-10
            assert abs(ds[1]-2*vehicle.box[2])<1e-10
        cases[vehicle.name]=dict(outlines=outlines,bound=bound,twist=twist,
                                  angles=[degrees(a) for a,s in commands])
    chain=json.loads(Path("reports/fleet04.json").read_text())
    sections=[]
    for i,(rear,front,width) in enumerate(((1.4,4.5,1.25),(1.5,5.8,1.25),(1.,2.8,1.15))):
        samples=[]
        for j,frame in enumerate(chain["paths"]):
            x,y=frame[i]
            if not i:
                yaw=4*j*chain["dt"]*tan(.12)/2.8
                assert abs(x*tan(.12)/2.8-sin(yaw))<1e-7
            else:
                xp,yp=frame[i-1]
                length=6 if i==1 else 3
                offset=-.6 if i==1 else -1.
                a=sections[i-1][j][0]
                dx=xp+offset*cos(a)-x
                dy=yp+offset*sin(a)-y
                assert abs(hypot(dx,dy)-length)<1e-7
                yaw=atan2(dy,dx)
            samples.append((yaw,footprint((rear,front,width),(x,y,yaw))))
        sections.append(samples)
    cases["chain"]=dict(outlines=[r for _,r in sections[0]],
                        extra=[[r for _,r in s] for s in sections[1:]])
    loads=static_loads(port().axles,[Load(32000,0),Load(72000,.4,.25)])
    assert abs(sum(map(sum,loads.values()))-104000*9.81)<1e-8
    result=dict(cases=cases,port=loads,mine=[mine_load(t/10) for t in range(11)],
                lean_deg=degrees(lean(6,.05)),rocker=rocker_side(.2,.05,-.1),
                track=track_motion(-1,1,2),polar=track_motion(1,1,2,(0,.4)))
    Path("reports/special04.json").write_text(json.dumps(result,allow_nan=False))
    print({k:(max(map(abs,v["angles"])),v["bound"]) for k,v in cases.items() if k!="chain"})
    print({k:v for k,v in result.items() if k not in ("cases","mine")})


if __name__=="__main__":
    check()
