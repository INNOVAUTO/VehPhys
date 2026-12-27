# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

## 1.2 follow-up

[Wheel dynamics and matched yaw reference](docs/wheels.md) · Wheel tests (local archive) · [Kinematic comparison](reports/yaw_baseline.json) · Design checks (local archive)

Seven targeted tests cover wheel torque, contact power, grade, derivative checks and invalid inputs. Torque-driven wheel groups extend the planar models without changing the registered state catalog. Field evidence remains limited to the previously described passenger vehicle and laboratory soil. See the 1.1 extracted test log (local archive) for the previous release. The optional reference package was absent in that archive.

# VehPhys 1.1 | Engineering audit of the 1.0 release

[Offline explorer](audit.html) · [Model inventory](docs/model_scope.csv) · [Scenario inventory](docs/scenario_scope.csv) · [Equations and verification](docs/extensions.md) · [Measured results](docs/measurements.md)

## Decision

Use the package for algorithm development, numerical experiments and regression testing within the stated domains. The strongest measured evidence is for **conditional yaw-rate prediction on a passenger vehicle**. It does not establish commercial truck, polar, off-road or planetary performance. No closed-loop road safety, operational design domain or certification claim follows from this release.

The old 72/72 figure tracked work items, including interface reviews. It is not a count of validated models. The earlier M4 and M5 summaries are too broad if read as ratings for whole vehicles. The tables here supersede those interpretations. Catalog rows include representations of the same physical system, isolated laws and learning methods. They must not be added together as distinct vehicles.

## What was actually shipped?

I verified the SHA-256 of the original archive, checked both ZIP integrity tests and compared all 21 original wheel modules byte for byte against the archived source. The four original core modules used by the new Jacobian checks also match the frozen release. [Original checks and new derivatives](reports/audit_v1.json).

|Classification|1.0|1.1|Interpretation|
|---|---:|---:|---|
|Step|23|23|Registered in LAYOUT, accepted by step and rollout|
|Reduced|3|11|Executable simplified dynamics or prediction outside that interface|
|Component|11|11|Individual equations or routines only|
|Partial|12|7|Some ingredients or a proxy, incomplete target|
|External|4|4|Selected upstream functions or engine runs|
|Study|15|12|Literature or design only|
|Total|68|68|Exhaustive against the original catalog only|

The step group is G02–G04, K01–K04, K06, A01, B04, L01–L02, D01–D05, W01–W02 and V01–V04. All have an independently written scalar equation evaluated with SciPy DOP853 at one interior initial condition per model. The [archived refinement sweep](reports/order.json) uses durations of **4–80 ms** and constant commands. The 16-substep endpoint differences are below 10⁻⁵ per state component. These short synthetic tests check numerical implementation, not identifiable physical fidelity. Not every case exhibited a measurable fourth-order slope because several errors reached roundoff.

The new comparison covers every scalar entry of each registered model's discrete state and input Jacobian at one point, 1,280 entries total. The largest scaled error was 3.55×10⁻¹⁰. No guarantee extends to discontinuities. [Evidence](reports/audit_v1.json) and [script](validation/audit_v1.py).

## Findings against the design goals

|Original goal|Evidence that survives review|Main limitation|
|---|---|---|
|Vehicle and state diversity|Planar, rotational wheel, ride, trailer and prediction states execute. A spatial rigid body RHS exists.|No fully coupled six-degree-of-freedom off-road chassis, jointed suspension and flexible tires in a single solver.|
|Special vehicles|Original load distribution and ideal steering were useful geometry tests. Version 1.1 adds tractor–semitrailer dynamics, loader kinematics, arbitrary paired axles, approximate rover load equalization, track shear and low-speed steering.|No measured trials for those configurations. The truck train lacks roll, dynamic vertical hitch loads and hydraulic control.|
|Road and terrain|Gridded friction and height, synthetic roughness, wind and compaction work are testable. The external Chrono baseline includes rigid and SCM terrain.|No hydroplaning, ice sheet failure, drifting snow, layered soil fracture, mesh impacts or variable gravity field. A low-gravity coefficient is not a planetary soil calibration.|
|Differentiability|Torch state and command checks, grade and roughness sensitivity, CPU and CUDA comparisons. The original JAX and CasADi comparison uses D01 only.|No general JAX/CasADi implementation or derivative through wheel lift, hard switches or resets.|
|Measurements|Seven ReV-StED recordings verified by published hashes. Direct D01 replay, steering-only D03 and a limited L01 braking experiment.|Single data source. Two yaw holdouts and one eligible braking holdout. No independent site, vehicle class or special-terrain validation.|
|Learning and planning|Gymnasium example, fitted linear transition, small policy optimization and approximate path tracking experiments run.|Synthetic full-state tasks. No camera-to-control benchmark. The linear-quadratic iLQR case reduces to Riccati recursion. MPPI uses a fixed sampling approximation.|
|World model and agents|Immutable downhill states, common random disturbances and constrained local calls are tested.|No learned latent world model, multi-agent traffic interaction or general security boundary.|
|External integrations|CommonRoad tests, selected LFDM C++ functions, Chrono runs and offline fixtures.|FASTSim, CARLA, SUMO, MuJoCo, FMI and ROS 2 were assessed only. Optional binaries are not installed by the wheel.|
|Distribution|Local wheel and source archive. Headless browser tests at three widths.|Shared runtime dependencies, no remote CI evidence. Original code has no owner-approved open-source license. No external publication.|

## Important negative results

1. **Lunar-gravity obstacle.** A six-wheel spring-supported deck on a 45 mm synthetic bump reaches a sampled minimum support force of 6.75 N at 0.75 s. The next interval is rejected at both tested step sizes. A separate equalizer approximation completes 1.5 s with a minimum of about 218 N. Neither result validates a real rover. The change in suspension assumptions matters more than a small integration error.
2. **Speed drift.** In recording 7, the steering-only D03 run produces 0.01883 rad/s yaw RMSE and 2.323 m/s speed RMSE. Good yaw agreement alone would conceal a missing longitudinal input.
3. **Braking.** Calibration improves RMSE but loses to coasting on a majority of eligible windows by absolute error. A pressure threshold selected on recording 5 stayed at zero. Do not treat the gain as a physical brake system map.
4. **Terrain.** The previous Chrono pressure–sinkage comparison has nonmonotone spatial differences. Its default fixed-ground mass also fails the original static reaction threshold. Retain both failures. The new synthetic track experiments do not resolve either external-engine issue.
5. **Differentiability.** The friction projection at its positive limit has left derivative 1 and right derivative 0. A finite automatic derivative at the limit is a branch choice. The explicit rollback test checks the rejected update's identity map, not sensitivity through physical impact.

## Remaining priorities

1. Acquire independent steering, wheel force, propulsion, brake torque, payload and road grade measurements with synchronized clocks and test identifiers. Predefine acceptance criteria before new holdout evaluation.
2. Add coupled roll, load transfer at the fifth wheel, lift and recontact mechanics. Validate measured wheel loads, rearward amplification and brake temperature under changing payload.
3. Replace the track approximation with measured shear histories, pressure distributions, soil transport, layered terrain and track drive dynamics. Verify the model on instrumented soil-bin and repeated-pass tests.
4. Extend the terrain model with drainage and water film measurements, ice and snow properties, polar thermal effects and a validated rocker-bogie mechanism. Treat floating ice and small-body operations as separate research projects.
5. Extend backend and event sensitivity tests, replay noisy asynchronous measurements and evaluate control algorithms on independent routes. Provide a formally approved license before describing the repository as open source.

## Reproduction

From the extracted source directory use Python 3.10 or newer and install the validation extras. Run these commands individually. The last three require the ReV-StED files downloaded by python -m validation.fetch07. The data are not embedded. The archived tables and visualizations work offline.

```text
python -m pytest -q
python -m validation.audit_v1
python -m validation.field_runs
python -m validation.extension_grad
python -m validation.measured
python -m validation.influence
python -m validation.brake_threshold
```

Rebuild the page with python -m viewer.audit. Run node viewer/check_audit.cjs where Playwright and Edge are available. Browser checks (local archive) cover data identity, filtering, selected output, rejection display and page width. The original lab.html and documents retain the original language and scope. Use this report and audit.html as the English entry points.


## Additional laboratory evidence

[Sand measurements](docs/measurements.md) cover two independent plate holdouts and four leave-one-out shear tests. Pressure RMSE was 5.30 and 12.83 kPa. Shear stress RMSE ranged from 1.38 to 14.10 kPa. The evidence applies to constitutive laws on one terrestrial sand. Tracked vehicle traction, repeated passes and planetary soil remain unvalidated.

The eight current offline pages use English. Historical records, including the frozen 1.0 archive and earlier engineering notes, retain their original language. The audit is the current reference for scope.

## Retrospective benchmark comparisons

Run `python -m validation.benchmarks` to reproduce [all comparisons](reports/benchmarks.json). A lower-is-better RMSE passes only if 100 × candidate < 95 × baseline before display rounding. Equality fails. No averaging across tests is used. This criterion was added after examining the recordings.

|Comparison|Relative RMSE reduction|Scope|
|---|---|---|
|D01 vs fixed 1:16 steering ratio|83.59%, 63.71%|Measured speed supplied on files 6 and 7|
|L01 vs coasting and constant speed|31.26%, 33.17%|File 7 only|
|Pressure vs default soil parameters|13.65%, 93.48%|Two plate tests|
|Inverse sinkage vs default parameters|16.70%, 99.11%|Same two plate tests|
|Shear vs default parameters|51.06%, 92.24%, 54.63%, 49.42%|Four folds at nominal 93 kPa|

The 12 comparisons clear the numerical threshold against these specific baselines. They are correlated and include two metrics from the same plate curves. This is evidence for parameter calibration against fixed defaults. It does not show superiority to other fitted constitutive models or leading published methods. Field performance of special vehicles remains unassessed. The empty braking subset on file 6 and unequal input information in the D03 comparison preclude corresponding acceptance claims.
