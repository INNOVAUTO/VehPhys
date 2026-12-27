"""Build a local-only LFDM subset and verify a force-driven common limit."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT/"third_party/snapshots"
BUILD = ROOT/"build/lf_native"
LOCK = json.loads((SNAP/"manifest.json").read_text(encoding="utf8"))


def pinned(path):
    key = "lf/wheeled_vehicle_models/"+path
    b = (SNAP/key).read_bytes()
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=LOCK[key]["blob_sha"]:
        raise ValueError("unverified source "+key)
    return b.decode("utf8")


def prepare():
    BUILD.mkdir(parents=True,exist_ok=True)
    (BUILD/"utils.h").write_text(pinned("utils/utils.h"),encoding="utf8")
    unit = ["#include <algorithm>","#include <cmath>"]
    for n, funcs in [(11,["computeVehRHS","tmxy_combined"]),(18,["computeVehRHS"]),(24,["initializeTireSus"])]:
        name = f"dof{n}"
        (BUILD/(name+".h")).write_text(pinned(f"{n}dof/{name}.h"),encoding="utf8")
        unit.append(f'#include "{name}.h"')
        src = pinned(f"{n}dof/{name}.cpp").replace("\r\n","\n")
        for func in funcs:
            start=src.index(f"void d{n}::{func}(")
            stop=src.index("\n}",start)+2
            unit.append(src[start:stop])
    unit.append((ROOT/"validation/native/lf_driver.cpp").read_text(encoding="utf8"))
    (BUILD/"probe.cpp").write_text("\n".join(unit),encoding="utf8")


def build():
    prepare()
    exe = BUILD/("probe.exe" if os.name=="nt" else "probe")
    local = ROOT/".local_refs/zig13/ziglang/zig.exe"
    env = dict(os.environ,ZIG_LOCAL_CACHE_DIR=str(BUILD/"cache"),ZIG_GLOBAL_CACHE_DIR=str(BUILD/"global"))
    compiler = [str(local),"c++"] if local.is_file() else [os.environ.get("CXX","c++")]
    subprocess.run([*compiler,"-std=c++17","-O0","probe.cpp","-o",exe.name],cwd=BUILD,env=env,check=True)
    return exe


def verify(output):
    rows={k:[] for k in ("body","split","static","tire")}
    for line in output.splitlines():
        key,*values=line.split()
        rows[key].append(list(map(float,values)))
    assert [len(v) for v in rows.values()]==[21,21,1,61]
    residual=[]
    for line,split in zip(rows["body"],rows["split"]):
        t=line[0]
        psi,u,v,r=.3*t,12.,.2*t,.07*t
        ref=[u*math.cos(psi)-v*math.sin(psi),u*math.sin(psi)+v*math.cos(psi),
             100*t/1500+v*r,900*t/1500-u*r,2200*t/2500]
        residual.extend(abs(a-b) for a,b in zip(line[1:],ref+ref+[0.],strict=True))
        residual.append(abs(split[1]-ref[-1]-160*t/2500))
    a,b,c,d,radial,susp=rows["static"][0]
    residual.extend([abs(a-b),abs(c-d),abs(a+b+c+d-1500*9.81),abs(a-radial),
                     abs(susp-1340*9.81*1.6/5.6)])
    for s,f,g in rows["tire"]:
        assert 0<=f<=4000.000001
        residual.append(abs(f-s*g))
    assert rows["tire"][10][1]==4000 and rows["tire"][-1][1]==3000
    assert all(math.isfinite(x) and x<1e-8 for x in residual)
    return dict(scope="11/18 planar limit, 18 split force, 24 static setup, 11 tire scalar",
                max_component_error=max(residual),samples=rows)


if __name__=="__main__":
    result=verify(subprocess.check_output([str(build())],text=True))
    (ROOT/"reports/lf_native.json").write_text(json.dumps(result,indent=2))
    print(result["scope"],result["max_component_error"])
