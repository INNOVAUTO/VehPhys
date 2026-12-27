"""Separate observed modules from combined scenario validation."""
import ast
from pathlib import Path
import json

# module, callable, test file, test name, limitation if partial
A={
"flat":("equations","rhs","road","flat_wheel_speed",""),
"force_limit":("equations","project","models","braking_limit_and_guarded_failure",""),
"per_wheel":("terrain","road_rhs","road","resample_and_reject",""),
"spin":("equations","rhs","road","flat_wheel_speed",""),
"road_3d":("surface","road_frame","stage02","surface","Local coordinate frame, no full surface dynamics"),
"normal_load":("coupled","advance","coupled","static_and_hole",""),
"profile":("terrain","Road","road","plane_gravity",""),
"suspension":("coupled","advance","coupled","gradient",""),
"roll":("coupled","advance","coupled","left_right_and_pitch",""),
"wet_law":("terrain","Road","road","resample_and_reject","Interpolation only, speed and texture uncalibrated"),
"pose":("equations","rhs","models","kinematic_symmetries",""),
"reverse":("equations","rhs","stage02","reverse",""),
"payload":("loading","static_loads","loading","tandem_payload","Static loads only, inertia fixed"),
"articulation":("articulated","chain","chain","chain_reduction_and_no_slip",""),
"multi_steer":("special","wheel_commands","special","no_slip","Actuators excluded"),
"grade":("terrain","road_rhs","road","plane_gravity",""),
"brake_heat":("actuators","update","actuators","heat_balance_fade",""),
"soil":("soil","deform","soil","pressure_inverse_and_shear","Prescribed pressure, traction evaluated separately"),
"history":("soil","deform","soil","reload_isolation_and_rollback",""),
"ice_law":("soil","climate","soil","climate","Temperature and slip approximation, uncalibrated"),
"snow":("soil","climate","soil","climate","Friction blending only, snow plowing and compaction excluded"),
"seasonal_ground":("soil","climate","soil","climate","Prescribed thermal settlement, no heat conduction"),
"contact_events":("coupled","advance","coupled","static_and_hole","Clipped at lift-off, no impact reset"),
"variable_g":("soil","deform","soil","mirror_gravity_and_gradient","Body and pressure tested separately, no gravity-dependent material law"),
"rocker_bogie":("special","rocker_side","special","terrain_surrogates","Planar linkage on one side"),
}


def check():
    import csv
    with Path("docs/scenario_scope.csv").open(encoding="utf8") as stream:
        names = {r["id"]:r["scenario"] for r in csv.DictReader(stream, delimiter=";")}
    d=json.loads(Path("scenarios.json").read_text(encoding="utf8"))
    assert len(d["profiles"])==31 and len(d["capabilities"])==39
    assert set(A)<=set(d["capabilities"])=={k for s in d["profiles"] for k in s["requires"]}
    results={}
    rows=["# 05 Scenario requirements and implementation evidence","",
          "Tested modules passed synthetic checks in isolation. Partial indicates incomplete coverage. Missing indicates no implementation evidence. Integration may still be required, field acceptance remains open. ","",
          "|ID|Task|Requirements|Partial or missing capabilities|","|---|---|---:|---|"]
    for s in d["profiles"]:
        gaps=[k for k in s["requires"] if k not in A or A[k][-1]]
        results[s["id"]]=dict(requires=s["requires"],gaps=gaps,field_validated=False)
        rows.append(f"|{s['id']}|{names[s['id']]}|{len(s['requires'])}|{', '.join(gaps) or 'Modules available, task validation required'}|")
    rows.extend(["","|Capability|Meaning|Module|Check|Limitations|","|---|---|---|---|---|"])
    features={}
    for k in d["capabilities"]:
        label = k.replace("_", " ")
        if k not in A:
            rows.append(f"|{k}|{label}|—|—|Missing|")
            features[k]={"status":"missing"}
            continue
        mod,func,test,case,limit=A[k]
        src=f"vehphys/{mod}.py"
        path=f"tests/test_{test}.py"
        for p,fn in [(src,func),(path,"test_"+case)]:
            tree=ast.parse(Path(p).read_text(encoding="utf8"))
            assert any(getattr(node,"name",None)==fn for node in tree.body),(p,fn)
        features[k]=dict(status="partial" if limit else "module",source=src,api=func,
                         test=path+"::test_"+case,limitation=limit)
        rows.append(f"|{k}|{label}|[{mod}.{func}](../../{src})|[{case}](../../{path})|{limit or 'Module tested'}|")
    assert len(results)==31
    Path("reports/capabilities05.json").write_text(json.dumps(dict(features=features,scenarios=results),
        ensure_ascii=False,indent=2),encoding="utf8")
    Path("docs/stages/05-coverage.md").write_text("\n".join(rows)+"\n",encoding="utf8")
    print({status:sum(x["status"]==status for x in features.values()) for status in ("module","partial","missing")})


if __name__=="__main__":
    check()
