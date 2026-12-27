# VehPhys: A Vehicle Dynamics Library for Physics-Based Design and Simulation

[Offline entry](../index.html) · [Interactive chassis tests](../chassis.html) · [Priority checklist](backlog.csv) · [Model inventory](model_scope.csv) · [Scenario inventory](scenario_scope.csv)

## What the counts mean

The original 68 rows include 61 mechanics, geometry, solver or component entries and seven learning or application entries. There are 31 operating scenario requirements. These are requirements, not 31 validated environments. The previous 23 fixed layouts and the new 34-ID interface overlap. Counts must not be added.

|Current class|Count|Meaning|
|---|---:|---|
|Step|34|Callable from get_model. Includes kinematics and reduced equations.|
|Reduced|2|Standalone reduced models outside the common interface.|
|Component|11|Independent constitutive or geometry functions.|
|Partial|4|Only part of the requested coupling exists.|
|External|4|Selected third-party checks or interfaces.|
|Study|9|No implementation satisfying the catalog description.|
|Example|4|Calibration or learning examples. No registration as vehicle models.|

This audit covers the original inventory. It makes no exhaustive claim about published models. A passing software test proves the tested relationship under the stated assumptions. Only the [measurement notes](measurements.md) and [transfer study](second_study.md) address the specified recorded data. W04, D08, the fleet and extreme environments lack matched vehicle measurements.

## Interface

Run from the source directory using PyTorch, or install the 1.3 wheel. Inputs use SI and radians. X is forward, Y left and Z up in the body frame. The public registry contains no world model, training loop or agent tool. The original functions step, rhs, rollout and linearize retain the 23 fixed layouts. The new interface exposes step, rollout, linearize, states and inputs. Configure each object once. The [layout viewer](../chassis.html) shows actual argument order.

```python
import torch
from vehphys import get_model
from vehphys.heavy import fleet
from vehphys.wheels import WheelGroup

car = get_model('W04')
x = torch.tensor([0,0,.55,0,0,0,10,0,0,0,0,0]+[31.25]*4, dtype=torch.double)
u = x.new_tensor([.02,.02,0,0,0,0,0,0])
result = car.rollout(x, u.repeat(10,1), dt=.005)
assert result.valid.all()
A,B = car.linearize(x,u,dt=.001)
tractor = get_model('A05',vehicle=fleet('farm'),wheel=WheelGroup(.5,60,10000))
print(tractor.states, tractor.inputs)
```

The second dimension of time-major controls may be a batch. Each invalid step rolls back the complete sample. Rollout retains its last accepted state and false validity thereafter. Derivatives apply only within a smooth branch. Saturation, zero-slip friction, clipping, contact events and terrain cell edges need separate one-sided analysis. K07 includes its steering delay queue in the state and D06 uses backward Euler. Both take one discrete update per supplied interval. A05 defaults to a port vehicle with force requests. Providing a WheelGroup switches to torque inputs and explicit wheel speed states. Padded steering inputs on fixed axles must remain zero. B06 uses prescribed belt speeds. Updating the rut history requires the separate rut_step interface.

## Equations and evidence

**G05.** The inertial point mass projects requested acceleration onto a disk of radius μg. A request of (6,8) m/s² with μg = 5 m/s² gives (3,4) m/s². This does not include motor power or aerodynamic load.

**D08.** Let V be prescribed forward speed, y lateral velocity at the roll axis, r yaw rate, φ positive roll that raises the left side, c = m_s h and J = I_s + m_s h². Use the original D01 axle forces and solve

    m (dy/dt + Vr) − c φ'' = F_front + F_rear
    J φ'' − c (dy/dt + Vr) = −(k − cg) φ − d φ'
    Iz dr/dt = a F_front − b F_rear

Eliminating lateral acceleration gives an effective inertia J − c²/m. The check assembles the descriptor matrix independently, exponentiates the augmented affine generator and compares the four states after 0.5 s. Peak absolute component differences at 20, 10 and 5 ms were 9.64e−8, 6.16e−9 and 3.89e−10 in the respective state units. The roughly sixteenfold reduction agrees with fourth-order RK4 on this smooth case. The model excludes load-sensitive cornering stiffness and wheel lift.

**W04.** Six spatial rigid-body degrees of freedom plus four wheel spins use 16 first-order states because the cyclic wheel angles are omitted. R = Rz(yaw) Ry(pitch) Rx(roll) maps body to world. For each reference point bᵢ below the CG, compute the site p + R bᵢ and velocity R(v + ω × bᵢ). Differentiate the same bilinear height patch as the surface sampler to form the upward unit normal n. The compression proxy is (road height − site height)n_z. Each normal force is its static preload plus stiffness times compression minus damping times normal speed. Tangent directions are the projected steering axis and its cross product with n. Project longitudinal stiffness times slip and lateral stiffness times slip angle onto the local friction disk. Use applied longitudinal force in Jw ωw' = T − Rw Fx. The original free-body solver supplies

    m(v' + ω × v) = Σ F_body + m Rᵀg
    I ω' + ω × Iω = Σ bᵢ × F_body

The [six-degree-of-freedom body reference](https://www.mathworks.com/help/vdynblks/ref/vehiclebody6dof.html) provides context for rigid-body kinematics. VehPhys uses its own stated axes, massless supports and contact laws. It omits independent unsprung masses, wheel gyroscopic terms, tire enveloping, camber dynamics and post-impact motion. At zero orientation on level terrain, a power identity checks chassis kinetic energy, wheel work, normal damping and tire dissipation. The stability guard is a local wheel-mode heuristic, not a stability proof. Refine the step and monitor validity.

The [five synthetic maneuvers](../reports/chassis130.json) use 10 m/s initial speed. Fine and coarse traces use 0.5 and 1 ms RK4 respectively. The report stores component-wise maximum absolute discrepancies, in state order. The 0.035 rad steering case ends at 0.11287 rad/s yaw rate. Split braking applies −190 N·m per wheel with μ = 0.16 left and 0.87 right. At −275 N·m the stronger test rejects the interval 0.340–0.345 s and retains the previous valid state. The code does not infer a measured lock time.

**W05.** For aligned wheels with known lateral forces, the remaining longitudinal capacities are hᵢ = sqrt((μᵢFzᵢ)² − Fyᵢ²). Equal utilization minimizes the maximum normalized force since |ΣFx| ≤ max(|Fxᵢ|/hᵢ) Σhᵢ. The allocator clips the common utilization and reports unmet force. This is a standalone quasi-static request, without yaw moment or electric limits. The separate drive_step couples steering lag, brake heat, regeneration and signed torque to W02 or W04. Energy is sampled at the initial wheel speed. Rejected samples commit neither actuator memory nor energy. The allocator is not applied implicitly.

**T09.** For a single scalar contact with prescribed speed, the [LuGre bristle formulation](https://tomgra.folk.ntnu.no/papers/friction.pdf) is implemented with Stribeck force g(v), k = |v|σ₀/g(v) and z' = v − kz. Held speed gives z_next = z + (v − kz)(1 − exp(−kΔt))/k with the continuous zero-rate limit. The returned force opposes the contact motion at steady sliding. This is a component and has no calibrated tire or road dataset.

## Reproduction and remaining work

Run python -m pytest -q for the offline suite, python -m validation.chassis130 for the spatial traces, python -m viewer.chassis for the replay and python -m validation.offline for the browser archive. The [priority checklist](backlog.csv) records remaining equipment, environment, identification, release and validation needs. The original code remains under the author's [copyright notice](../COPYRIGHT.md). See the [MIT License](../LICENSE) and [third-party notices](../third_party/README.md).
