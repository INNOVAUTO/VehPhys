"""Inspect design requirements and synthetic limiting cases, not operational limits."""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def missing(scenarios, model, case):
    """A match means declared requirements only. No vehicle model runs here."""
    available = set(scenarios["design_targets"][model])
    return sorted(set(case["requires"]) - available)


def brake_moment(mu_left, mu_right, mass, gravity, track):
    """Flat symmetric four-wheel fixture. Equal loads and all wheels saturated."""
    # Mz = -sum(y_i * Fx_i), y positive left, braking forces negative.
    total = 0.0
    for y, mu in ((track/2, mu_left), (-track/2, mu_right)):
        side_fx = -mu * mass * gravity / 2
        total -= y * side_fx
    return total


def synthetic_checks():
    mass, g, track = 1500.0, 9.81, 1.6
    left = brake_moment(0.8, 0.2, mass, g, track)
    right = brake_moment(0.2, 0.8, mass, g, track)
    uniform = brake_moment(0.5, 0.5, mass, g, track)
    assert math.isclose(left, 3531.6)
    assert math.isclose(left, -right) and uniform == 0
    print(f"split left/right/mean Mz (N m): {left:.1f}, {right:.1f}, {uniform:.1f}")

    # 8% denotes vertical / horizontal, not eight degrees. No losses included.
    angle = math.atan(0.08)
    route_m, loaded_kg = 1000.0, 50000.0
    height_drop = route_m * math.sin(angle)
    potential_j = loaded_kg * g * height_drop
    assert math.isclose(potential_j / route_m, loaded_kg*g*math.sin(angle))
    print(f"synthetic descent: drop={height_drop:.3f} m, energy={potential_j/1e6:.3f} MJ")

    # Same inertial mass. Gravity changes weight, not a complete soil model.
    weights = [100.0 * gravity for gravity in (9.81, 1.62, 3.71)]
    assert weights[1] < weights[2] < weights[0]
    print("100 kg static weight Earth/Moon/Mars (N):", *weights)


def main():
    sc = read_json("scenarios.json")
    models = read_json(sc["model_catalog"])
    spec = read_json("examples/d03-spec.json")
    cases = {p["id"]: p for p in sc["profiles"]}
    targets = sc["design_targets"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", nargs="?", choices=sorted(targets))
    parser.add_argument("scenario", nargs="?", choices=sorted(cases))
    args = parser.parse_args()
    if bool(args.model) != bool(args.scenario):
        parser.error("provide both model and scenario or neither")
    if args.model:
        gaps = missing(sc, args.model, cases[args.scenario])
        print(args.model, args.scenario, "MISSING" if gaps else "DESIGN MATCH ONLY", *gaps)
        return

    ids = {entry["id"] for entry in models["entries"]}
    caps = set(sc["capabilities"])
    assert len(cases) == len(sc["profiles"]) and cases
    assert set(targets) <= ids
    assert all(set(t) <= caps for t in targets.values())
    assert set(spec["scenario_contract"]["capabilities"]) == set(targets[spec["model_id"]])
    assert (ROOT / "examples" / spec["scenario_contract"]["catalog"]).resolve() == ROOT / "scenarios.json"
    for case in cases.values():
        assert case["requires"] and set(case["requires"]) <= caps
        assert set(case["candidate_components"]) <= ids
        assert case["refs"] and set(case["refs"]) <= models["references"].keys()
    pairs = {(m, p) for m in targets for p in cases if not missing(sc, m, cases[p])}
    assert pairs == {("K03", "H01"), ("D03", "P01"), ("W02", "P01"), ("W02", "P02")}
    print(f"{len(targets)*len(cases)} design checks, {len(pairs)} preliminary matches:")
    for pair in sorted(pairs):
        print(*pair)
    synthetic_checks()


if __name__ == "__main__":
    main()
