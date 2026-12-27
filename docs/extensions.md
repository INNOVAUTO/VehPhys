# Special vehicles, terrain and sensitivity analysis

[Inventory](model_scope.csv) · [Runs](../reports/field_runs.json) · [Tests](../tests/test_extensions.py) · [Low-speed tests](../tests/test_parking.py)

## API and conventions

Use SI units, positive X forward, positive Y left, positive yaw counterclockwise and angles in radians. State and control arrays share floating dtype, device and leading batch dimensions. These are additional functions. They do not change the original 23-model registry. Rates contains dx, valid and aux. The optional integrator uses zero-order hold and RK4, rejects invalid stages and restores each rejected sample. Inspect valid before using an output. A caller must handle stopping, reversal or selecting a new model.

```python
import torch
from vehphys.heavy import fleet, multi_axle, integrate
from vehphys.terrain_ext import test_road
p = fleet("mine", load=0.6)
x = torch.tensor([0., 0., 0., 6., 0., 0.], dtype=torch.float64)
u = x.new_tensor([.025,.025,0.,0.,-50000.,-50000.,-50000.,-50000.],
                 requires_grad=True)
slope = x.new_tensor(-.06, requires_grad=True)
road = test_road(x, "haul", slope=slope)
out = integrate(multi_axle, x, u, vehicle=p, road=road, dt=.02, steps=4)
assert out.valid
print(out.x, torch.autograd.grad(out.x[3], (u, slope)))
```

## Multi-axle deck

[heavy.py](../vehphys/heavy.py) accepts port, mine, farm and three rover gravity presets or a custom symmetric axle layout. Inputs list all module steer angles followed by all longitudinal force requests in N. Each axle contributes left then right modules. A dual pair is one module. Fixed axles require exactly zero steer. The state is [X,Y,ψ,vx,vy,r] at the center of mass.

For a module at (xᵢ,yᵢ), rotate (vx−r yᵢ,vy+r xᵢ) into the wheel frame. The lateral request is −Cᵢ αᵢ with Cᵢ proportional to current load. Project the combined force onto the friction circle and rotate back. The yaw moment is Σ(xᵢFyᵢ−yᵢFxᵢ). Net force includes the local gravity components. Optional wind is a prescribed planar wrench. The example computes it once from initial apparent wind. Recompute at each control interval for feedback.

The free deck fits a stiffness-weighted plane to the sampled heights. The residual changes local spring compression. Let K be the diagonal spring stiffness matrix, H have rows [1,xᵢ,yᵢ], and b=[mgₙ,−hΣFxᵢ,−hΣFyᵢ]. Then

    Fz = K(z − Hq),     (HᵀKH) q = HᵀKz − b.

The implementation uses centered longitudinal coordinates and left/right symmetry to diagonalize the fit. Eight iterations couple load and tire force. If the last change exceeds 10⁻⁵ of normal weight, a module has nonpositive support or forward wheel speed falls to 0.1 m/s, reject the interval. No post-lift trajectory is inferred. Axle reactions reduce to the original static mine calculation, and the symmetric two-axle zero-height example matches W01 with the corresponding stiffness. This approximation neglects pitch and roll inertia.

The optional rover equalizer uses half the load on each wheel of each middle/rear bogie. With projected stations +1, 0, −1 m and total longitudinal normal moment M, the front fraction is (M/W+0.5 m)/1.5 m. The two side totals satisfy roll equilibrium. The two link angles use sampled height differences with fixed projected spans, limited to absolute sine 0.2. These are small-angle static equations. No motor, differential, link inertia or wheel impact has been inferred.

## Coupled articulated motion

A03 uses hinge position, front and rear headings, global hinge velocity and both yaw rates. Commands are front steer, three longitudinal axle forces and a hinge torque. For each rigid body i with signed center offset dᵢ, body axis eᵢ and left normal nᵢ,

    aᵢ = aH + dᵢ nᵢ ṙᵢ − dᵢ eᵢ rᵢ²
    (Iᵢ + mᵢ dᵢ²) ṙᵢ + mᵢ dᵢ nᵢᵀ aH = Mᵢ,H.

Summing the linear momentum equations eliminates internal hinge force. Substitution of the angular equations gives a 2 × 2 symmetric positive definite system for aH. Tests reconstruct joint action and reaction, moments about both centers, and the kinetic-energy rate. The yaw constraint is exact in this representation, but tire forces use static vertical reactions and a simplified linear law with friction projection. No reverse or rollover prediction.

A06 uses the front axle position, front heading and articulation γ. The front and rear hinge distances a,b are positive. Projecting hinge velocity onto the rear lateral axis yields r=(v sin γ+b γ̇)/(b+a cos γ). Both directions are tested. This kinematic assumption breaks down under lateral slip, an issue in [underground loader navigation](https://www-personal.acfr.usyd.edu.au/nebot/publications/lhd.pdf).

## Low-speed formulations

[parking.py](../vehphys/parking.py) implements K05 Ackermann angles, K07 a steering command queue and a first-order servo, B01 a front-steered tricycle, and B05 constant instantaneous centers of rotation. Steering queue state is explicit, including on rejected commands. These functions describe rolling kinematics, not tire or rollover limits.

D06 solves the two lateral equations simultaneously by backward Euler after multiplying by prescribed speed U. If M is the inertia matrix and M q̇ = A(U)q/U + Bδ, then (UM−Δt A) q⁺=UMq+Δt UBδ. At U=0 the lateral states go to zero. Test residuals use the original D01 at U>0. The low-speed regularization is inspired by [Ge et al.](https://arxiv.org/abs/2011.09612) and uses a coupled solve here. It does not establish tire fidelity at standstill.

## Tracks and road surfaces

[terrain_ext.py](../vehphys/terrain_ext.py) uses a uniform footprint pressure p=mgₙ/(2BL), prescribed positive belt speeds and small grade. Bekker sinkage z=[p/(kc/B+kφ)]^(1/n). Midpoint quadrature uses 24 strips per belt. Relative slip velocity times local residence time gives displacement j. Janosi–Hanamoto shear magnitude is (c+p tan φ)(1−exp(−|j|/K)) opposed to slip. Compare the parameter convention in [Chrono SCM](https://api.projectchrono.org/9.0.0/vehicle_terrain.html). Tests check dissipated slip power, left/right reversal and the straight uniform-slip analytical integral. In a turn the local velocity is held constant over residence time.

Compaction resistance per belt is B∫p(z) dz from previous peak depth to current depth, or zero on reloading below peak. rut_step samples the previous leading-edge depth and writes a new immutable footprint history after acceptance. Its support mask is discrete. The original road supplies slope. Rut sidewall guidance, elastic recovery, transported soil and traction changes from compaction are absent. One vehicle per stored history. The two synthetic passes use the same initial vehicle state. Approximate compaction work by left sums of resistance × speed × time is 2584 J then 172 J. The grid and plasticity assumption strongly affect this ratio.

The periodic roughness generator uses a one-sided displacement spectrum G(f)=G₀(f/0.1)^(−w), with f in cycles/m, G₀ in m³ and harmonic amplitude √(2GΔf). The finite-band variance is checked against ΣGΔf. Background on [artificial road profiles](https://link.springer.com/article/10.1007/s40534-017-0122-1). Synthetic road presets are not certified road classes or calibrated friction maps. The default paved profile is the same across the width. The ice patch is an imposed friction transition, not a thermal phase model.

## Numerical checks

[Time-step comparison](../reports/field_runs.json) uses 25 ms outputs. Each case compares two integrations differing by a factor of two in substeps. max_change is a vector in state order over the common valid prefix. A rejected run is truncated. The earlier rover run in [initial results](../reports/field_runs_initial.json) started too far from the bump and showed a 0.0219 maximum component change on Earth. The final test moves the initial position to 2 m and uses 4 and 8 substeps. These two changes prevent attributing differences solely to refinement.

[Derivative checks](../reports/extension_grad.json) use eight independent samples and eight steps. A scalar weighted state average is differentiated with respect to a control scale. The truck also varies grade and profile amplitude. Central steps are 10⁻⁵ for FP64 and 0.002 for FP32. Largest scaled differences across CPU and CUDA are 1.78×10⁻¹⁰ and 1.50×10⁻⁴ respectively. This is directional evidence. Full single-step state and control gradchecks cover loader, semitrailer, farm tractor and tracks in FP64. At hard friction saturation the two one-sided slopes differ. Contact masks, changes in FIFO length and validity flags are discrete. Use the event flags in optimization and separately test transitions.
