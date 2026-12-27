"""Generate model cards and stage 01 evidence matrix without importing torch."""
import json
import runpy
from pathlib import Path

layout = runpy.run_path("vehphys/registry.py")["LAYOUT"]
read = lambda name: json.loads(Path(name).read_text(encoding="utf8"))
catalog = read("catalog.json")
review = read("model_review.json")
local = read("reports/evidence.json")["local"]
assert layout.keys() == local.keys()
units = {}
for unit, fields in [
    ("m","X Y Xc Yc Xr Yr s ey z zs zu zr zf zl zFL zFR zRL zRR road_front road_rear road_left road_right roadFL roadFR roadRL roadRR"),
    ("rad","psi delta df dr gamma beta epsi grade_angle pitch roll dFL dFR dRL dRR"),
    ("m/s","VX VY vx vy v vR V v_left v_right U wind_along vs vu vz vf vr vl vFL vFR vRL vRR"),
    ("rad/s","r p q pitch_rate roll_rate omega wf wr wFL wFR wRL wRR delta_rate df_rate dr_rate"),
    ("m/s²","AX AY a aR aC dvx"),("m/s³","jerk"),("1/m","curvature road_curvature"),
    ("1/(m·s)","curvature_rate"),("N","fx_front fx_rear FxFL FxFR FxRL FxRR force active_force"),
    ("N·m","net_torque Tf Tr TFL TFR TRL TRR")
]:
    for k in fields.split():
        assert k not in units
        units[k] = unit

points = {}
for ref, names in [
    ("Prediction point","G02 G03 G04"),("Rear axle center","K01 K03 K04 A01"),
    ("Center of mass","K02 K06 D01 D02 D03 D04 D05 W01 W02"),("Drive axle center","B04"),
    ("Longitudinal path coordinate","L01"),("Equivalent wheel mass","L02"),("Static equilibrium perturbation","V01 V02 V03 V04")
]:
    for k in names.split():
        points[k] = ref
assert points.keys() == layout.keys()
cards = {}
rows = ["# Model evidence matrix", "", "Filled squares mark tested state equations. Open squares indicate entries outside the common step function, see the audit for component and external comparisons. M0 is the minimum classification, M2 indicates execution, without a field validation claim. ", "",
        "[Review](docs/07-decisions.md) · [Machine-readable cards](reports/cards.json) · [Evidence](reports/evidence.json)", "",
        "|Model|Minimum level|Type|Reference point|State / Input dimensions|References|","|---|---|---|---|---|---|"]
import csv
with Path("docs/model_scope.csv").open(encoding="utf8") as stream:
    scope = {r["id"]:r for r in csv.DictReader(stream, delimiter=";")}
for item in catalog["entries"]:
    key = item["id"]
    refs = sorted(set(item["refs"] + review[key]["refs"]))
    assert refs and set(refs) <= catalog["references"].keys()
    card = dict(item, refs=refs, stage=review[key]["status"], minimum="M0")
    size = "—"
    if key in layout:
        x, u = layout[key]
        assert [x,u] == [local[key]["states"], local[key]["inputs"]]
        card.update(minimum="M2", reference=points[key],
                    state_si=[(v,units[v]) for v in x.split()],
                    input_si=[(v,units[v]) for v in u.split()])
        size = f"{len(x.split())} / {len(u.split())}"
    cards[key] = card
    marker = "■ M2" if key in layout else "□ M0"
    rows.append(f"|{key} {scope[key]['model']}|{marker}|{scope[key]['release']}|{points.get(key,'—')}|{size}|{', '.join(refs)}|")
assert len(cards) == len(catalog["entries"]) == 68 and cards.keys() == review.keys()
Path("reports/cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf8")
Path("MODEL_STATUS.md").write_text("\n".join(rows)+"\n",encoding="utf8")
print(len(cards), len(layout))
