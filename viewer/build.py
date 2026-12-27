"""Build the offline design explorer from the catalog and validation results."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sources = {
    "catalog": "catalog.json",
    "sc": "scenarios.json",
    "audit": "model_review.json",
    "e": "reports/evidence.json",
    "sweep": "reports/step_study.json",
}
data = {k: json.loads((ROOT / path).read_text(encoding="utf8")) for k, path in sources.items()}
models = {r["id"] for r in data["catalog"]["entries"]}
assert set(data["audit"]) == models
assert {k for k, v in data["audit"].items() if v["status"] == "方程"} == set(data["e"]["local"])
for item in data["audit"].values():
    assert set(item["refs"]) <= data["catalog"]["references"].keys()
assert len(data["e"]["tracks"]) == 12
for case in data["e"]["tracks"]:
    if case["speed"] == 5 and case["angle"] == 0.02 and case["mu"] == 0.9:
        assert case["models"]["W02"]["saturation_steps"] == 0, "re-run corrected validation"
if __package__:
    from .english import localize
else:
    from english import localize
localize(data)
payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
    "<", r"\u003c"
)
template = (ROOT / "viewer" / "template.html").read_text(encoding="utf8")
assert template.count("__RECORDS__") == 1
(ROOT / "explorer.html").write_text(template.replace("__RECORDS__", payload), encoding="utf8")
print("explorer.html generated")
