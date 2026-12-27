"""Regenerate the terrain demonstration. All inputs synthetic."""
from pathlib import Path
import json
import torch
from vehphys.terrain import Road
from vehphys.soil import initial,deform,climate
from vehphys import rollout


def experiment():
    y,x=torch.meshgrid(torch.linspace(-2,2,41,dtype=torch.double),
                       torch.linspace(-2,10,121,dtype=torch.double),indexing="ij")
    one=torch.ones_like(x)
    wet=((x>1.) & (x<4.) & (y>0.)).double()
    state=x.new_tensor([0.,0.,0.,9.,0.,0.,25.,25.,25.,25.])
    act=x.new_tensor([0.]*4+[-650.]*4).repeat(40,1)
    tracks=[]
    for w in (wet,wet.flip(0),0*wet):
        r=Road(.03*x,.85*one,.18*one,w,(-2.,-2.),.1)
        z=rollout("W02",state,act,road=r,dt=.01,substeps=10)
        assert z.valid.all()
        tracks.append(z.x)
    torch.testing.assert_close(tracks[0][:,5],-tracks[1][:,5],atol=1e-10,rtol=1e-9)
    assert tracks[0][-1,5]<0 and tracks[2][:,5].abs().max()<1e-12
    # Individual world commits. A second identical pass and a heavier shifted pass
    # start from the same unloaded snapshot.
    zero=torch.zeros_like(one)
    j=zero.new_zeros((*x.shape,2))
    def traverse(base,pressure,shift):
        h=base.fork()
        for i in range(81):
            mask=((x-.1*i).abs()<.14)&((y.abs()-.8).abs()<.14)
            if shift:
                mask=((x-.1*i).abs()<.14)&(((y-shift).abs()-.8).abs()<.14)
            displacement=j.clone()
            displacement[...,0]=mask*.01
            h=deform(h,mask.to(x.dtype)*pressure,displacement).state
        return deform(h,zero,j)
    virgin=initial(one)
    first=traverse(virgin,24000.,0.)
    snapshot=first.state.fork()
    same=traverse(snapshot,24000.,0.)
    heavy=traverse(snapshot,36000.,.2)
    restored=deform(snapshot,zero,j)
    assert torch.equal(same.depth,first.depth) and torch.equal(restored.depth,first.depth)
    assert heavy.depth.max()>first.depth.max() and not virgin.peak.any()
    T=(x-4)*2
    mu,offset=climate(T,.75*one,.2*one,.2*one,.04)
    results=dict(shape=list(one.shape),spacing=.1,origin=[-2,-2],timeStep=.01,
        yaw=[z[:,5].tolist() for z in tracks],wet=wet.tolist(),
        depth_mm=[(1000*z.depth).tolist() for z in [first,same,heavy,restored]],
        climate_mu=mu.tolist(),thaw_mm=(-offset*1000).tolist())
    Path("reports/terrain05.json").write_text(json.dumps(results,allow_nan=False),encoding="utf8")
    print("yaw endpoints",[z[-1] for z in results["yaw"]])
    print("residual mm",[max(map(max,m)) for m in results["depth_mm"]])


if __name__=="__main__":
    experiment()
