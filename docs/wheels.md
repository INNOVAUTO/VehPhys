# Wheel rotation and validation in VehPhys 1.2

[Vehicle replay](../lab.html) · [Swept paths](../stage04.html) · [Matched benchmark](../reports/yaw_baseline.json) · [Engineering audit](../AUDIT.md)

## Scope

The 23 registered state layouts are unchanged. The optional `vehphys.wheels.rolling` function adds one angular speed for each axle side to the six planar states of `multi_axle`. This enables torque control, longitudinal slip diagnostics and differentiation through wheel inertia, local surface friction and load redistribution. Each axle side may represent dual tires. The same effective radius, equivalent inertia and stiffness apply to every group in a vehicle. All examples use synthetic parameters.

|Vehicle|Wheel groups|States|Unresolved effects|
|---|---:|---:|---|
|Port transporter|12|18|Hydraulic suspension, steering actuator dynamics and compliance|
|Haul truck|4|10|Unequal tire loads within dual wheels, powertrain and thermal coupling|
|Farm tractor|4|10|Different front and rear radii, implements and soil transport|
|Rover|6|12|Joint dynamics, rock impacts, deformable material and vacuum effects|

## Equations and checks

For a wheel group at body coordinates (a,b), project the local velocity (u − rb, v + ra) onto the steered rolling direction to obtain V. With forward speed V > 0.1 m/s, the dimensionless slip is κ = (Rω − V)/V. The requested longitudinal force is Cκ κ. The parent model projects the combined longitudinal and lateral force onto the friction circle using the local normal load. Use the **applied** wheel-frame force in J dω/dt = T − R Fx. See the [tire slip convention](https://www.mathworks.com/help/sdl/ref/tiremagicformula.html). The force law here is linear before projection.

On level ground without wind the rate of change of planar and rotational kinetic energy equals Σ Tω − Σ[Fx(Rω − V) − Fy Vlat]. The second sum is dissipated power. The tests independently calculate the kinetic energy derivative for five configurations. A separate test verifies grade acceleration and per-sample rejection. A central difference checks the integrated velocity derivative with respect to torque.

```python
import torch
from vehphys.heavy import fleet, integrate
from vehphys.wheels import rolling, WheelGroup
from vehphys.terrain_ext import test_road

x = torch.tensor([1.13,.17,.04,5,.02,.01,10.,10.,10.,10.], dtype=torch.double)
u = x.new_tensor([.02,.02,0,0,40,50,60,70], requires_grad=True)
out = integrate(rolling, x, u, steps=2, vehicle=fleet("farm"),
                wheel=WheelGroup(.5,60,10000), road=test_road(x,"thaw"))
assert out.valid
print(torch.autograd.grad(out.x[3], u)[0])
```

Zero-order hold and fixed-step RK4 are explicit. Resolve the wheel relaxation time J V / (Cκ R²), check step halving and inspect validity before using gradients. Negative wheel speed, loss of contact, unsupported steering or a failed load iteration rejects the update. Piecewise gradients exclude branch transitions, wheel lock and impacts. Neither ABS nor a standstill friction law is included.

## A more demanding measured benchmark

Use `python -m validation.yaw_baseline` with verified [ReV-StED recordings](https://doi.org/10.5281/zenodo.15270060) and the [existing selection protocol](measurements.md). The new reference fits gain g and offset b independently by least squares on files 1–4. It predicts the next yaw rate as v(gθ + b)/L for wheelbase L = 2.8 m. The D01 baseline calibration uses the same training records. Each method receives measured speed and steering at the start of each interval. Both are evaluated after 25 warm-up steps, on 75 samples per window.

|File|Windows|Fitted kinematic RMSE (rad/s)|D01 RMSE (rad/s)|Relative reduction|Windows with lower D01 MSE|
|---|---:|---:|---:|---:|---:|
|6|528|0.005427|0.004052|25.34%|335|
|7|117|0.026687|0.018368|31.17%|87|

Both reductions exceed 5% using unrounded values. The results are retrospective comparisons on previously examined recordings. The static approximation ignores tire relaxation and lateral dynamics. Comparisons with alternative dynamic models, independent sites and instrumented heavy vehicles remain open. Vehicle artwork illustrates the calculated poses and is unsuitable for physical clearance measurements.

## Contributions and limits

The engineering contribution is a common workflow for domain checks, differentiable simulation, measured replay and explicit counterexamples. The same wheel-group equations can be evaluated under changes in axle geometry, load, friction, terrain height and gravity. The models themselves use established mechanics. No claim of a new tire law, worldwide priority or field certification is made.
