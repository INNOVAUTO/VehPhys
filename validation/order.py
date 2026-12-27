"""Independent scalar NumPy oracle for v0.1 fixed parameters and smooth interior points."""
import json
from pathlib import Path
from math import cos, sin, tan, atan, hypot, log2
import numpy as np
import torch
from scipy.integrate import solve_ivp
from vehphys import LAYOUT, step


def oracle(k, q, u):
    if k == "G02":
        return [*q[2:], *u]
    if k in ("G03","G04","B04"):
        if k == "B04":
            v, r = sum(u)/2, (u[1]-u[0])/1.6
            return [v*cos(q[2]), v*sin(q[2]), r]
        a, r = u if k == "G03" else q[4:]
        return [q[3]*cos(q[2]), q[3]*sin(q[2]), r, a]+([0,0] if k=="G04" else [])
    if k[0]=="K" or k=="A01":
        yaw,v = q[2:4]
        if k=="K04":
            return [v*cos(yaw), v*sin(yaw), v*q[5], q[4], *u]
        front = tan(u[1] if len(q)==4 else q[4])
        rear = tan(q[5]) if k=="K06" else 0.
        vz = v if k!="K02" else v/hypot(1,front*1.6/2.8)
        r = vz*(front-rear)/2.8
        w = vz*rear+1.6*r if k in ("K02","K06") else 0.
        out = [vz*cos(yaw)-w*sin(yaw), vz*sin(yaw)+w*cos(yaw), r, u[0]]
        if len(q)>4:
            out.extend(u[1:])
        if k=="A01":
            out.append(r-v*sin(q[5])/8.1)
        return out
    if k=="L01":
        dv=q[1]-u[2]
        return [q[1],(u[0]-.4*dv*abs(dv))/1500-9.81*(sin(u[1])+.012*cos(u[1]))]
    if k=="L02":
        f=1e5*(.32*q[1]/q[0]-1)
        assert abs(f)<1500*9.81
        return [f/1500,(u[0]-.32*f)/1.4]
    if k in ("D01","D02"):
        v,r=q[-2:]
        U=u[1]
        y=80000/1500
        m=80000/2500
        out=[-2*y*v/U+(.4*y/U-U)*r+y*u[0],.4*m*v/U-4*m*r/U+1.2*m*u[0]]
        return [v+U*q[1],r-U*u[2],*out] if k=="D02" else out
    if k[0]=="V":
        arms={"V01":[[1]],"V02":[[1,-1.2],[1,1.6]],"V03":[[1,.8],[1,-.8]],
              "V04":[[1,.8,-1.2],[1,-.8,-1.2],[1,.8,1.6],[1,-.8,1.6]]}
        B=np.array(arms[k])
        n,d=B.shape
        T=np.column_stack((B,-np.eye(n)))
        h=n+d
        masses=np.array({"V01":[335],"V02":[1340,2100],"V03":[1340,620],
                         "V04":[1340,620,2100]}[k]+[40 if n==1 else 160/n]*n)
        # V01 is literally one corner. Only V02/V03 aggregate two corners per site.
        corners_per_site = 2 if k in ("V02","V03") else 1
        force=-corners_per_site*T.T@T@(22000*q[:h]+1600*q[h:])
        if n==1:
            force+=u[1]*T[0]
        force[d:]+=190000*corners_per_site*(u[:n]-q[d:h])
        return [*q[h:],*(force/masses)]
    psi,s,t,r=q[2:6]
    v=complex(s,t) if k!="D04" else s*complex(cos(t),sin(t))
    wheels=k.startswith("W")
    count=4 if wheels else 2
    F=0j
    M=0.
    spins=[]
    for i in range(count):
        front=i<count//2
        arm=complex(1.2 if front else -1.6, (.8 if i%2==0 else -.8) if wheels else 0)
        d=u[i] if wheels else (u[0] if front else 0.)
        rot=complex(cos(d),sin(d))
        local=(v+1j*r*arm)/rot
        assert local.real>1
        fy=-160000/count*atan(local.imag/local.real)
        fx=u[-count+i]
        if len(q)>6:
            fx=4e5/count*(.32*q[6+i]/local.real-1)
            spins.append((u[-count+i]-.32*fx)*count/5.6)
        assert hypot(fx,fy)<1500*9.81*(1.6 if front else 1.2)/2.8*2/count
        force=rot*complex(fx,fy)
        F+=force
        M+=(arm.conjugate()*force).imag
    dp=v*complex(cos(psi),sin(psi))
    dv=F/1500-1j*r*v
    pair=(dv.real,dv.imag) if k!="D04" else ((dv/v).real*s,(dv/v).imag)
    return [dp.real,dp.imag,r,*pair,M/2500,*spins]


def verify():
    evidence=json.loads(Path("reports/evidence.json").read_text())["local"]
    out={}
    rows=["# Stage 02 Independent integration check","",
          "Default parameters, initial state and constant inputs from the [reference point](../../reports/evidence.json). Independent scalar equations with SciPy DOP853 compared against PyTorch RK4. Step counts 2, 4, 8, 16, maximum absolute endpoint error over components, in state units. Both final errors must exceed 10⁻¹¹ to estimate the order. Unsaturated lateral forces, positive wheel speeds, no events. Local checks in smooth regions only. ","",
          "|Model|Duration s|2 steps|4 steps|8 steps|16 steps|Final order|","|---|---:|---:|---:|---:|---:|---:|"]
    for k in LAYOUT:
        x,u=[torch.tensor(evidence[k][field],dtype=torch.float64) for field in ("point","action")]
        dt=.004 if k in ("L02","D05","W02") else .012 if k.startswith("V") else .08
        ref=solve_ivp(lambda _,q:oracle(k,q,u.numpy()),(0,dt),x.numpy(),
                      method="DOP853",atol=1e-14,rtol=5e-14)
        assert ref.success
        errors=[]
        for n in (2,4,8,16):
            y=step(k,x,u,dt=dt,substeps=n)
            assert y.valid and not y.saturated,k
            errors.append(float(np.max(np.abs(y.x.numpy()-ref.y[:,-1]))))
        order=log2(errors[-2]/errors[-1]) if min(errors[-2:])>1e-11 else None
        print(k,errors[-1],order,flush=True)
        assert errors[-1]<1e-5,k
        out[k]=dict(duration=dt,errors=errors,order=order)
        rows.append(f"|{k}|{dt}|"+''.join(f"{e:.3g}|" for e in errors)+
                    ("Near numerical precision|" if order is None else f"{order:.3f}|"))
    Path("reports/order.json").write_text(json.dumps(out,indent=2))
    Path("docs/stages/02-order.md").write_text("\n".join(rows)+"\n",encoding="utf8")


if __name__=="__main__":
    verify()
