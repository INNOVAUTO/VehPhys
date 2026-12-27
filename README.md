![VehPhys](viewer/vehphys.svg)

# VehPhys: A Vehicle Dynamics Library for Physics-Based Design and Simulation

**Version 1.3.0** · [Quick start](#quick-start) · [Model inventory](docs/model_scope.csv) · [Validation guide](docs/validation.md) · [中文](README.zh.md)

## Overview

VehPhys is a PyTorch library for studying how vehicle motion changes with steering, loading and road conditions. Start with a point mass to estimate feasible acceleration, use a bicycle model to study handling, or resolve individual wheel speeds and contact loads with a spatial vehicle model.

For a first look, download and extract the repository, then open `index.html` in a browser. The interactive replays work offline without Python.

![Oblique view of a vehicle on a graded road in the offline replay](reports/car1.png)

## Key Features

- Inspect ordered states and inputs before running a model. All models use SI units and radians.
- Advance one step, simulate a sequence of commands or linearize around an operating point.
- Evaluate batches of trajectories and differentiate through smooth portions of a simulation with PyTorch (Baydin et al., 2018).
- Check the validity of each trajectory and compare responses with analytical solutions, independent implementations or recorded measurements.

## Model Library

Use `get_model(id)` to access **34 model IDs**. These include the 23 original fixed layouts. The [full inventory](docs/model_scope.csv) also identifies standalone components, partial implementations and research topics.

| Study | Model | Main assumption |
| --- | --- | --- |
| Acceleration limits | `G05` · Point mass | Isotropic friction limit on level ground |
| Steering response | `K07` · Kinematic bicycle | Steering lag and an explicit delay queue |
| Handling and roll | `D08` · Dynamic bicycle | Small angles and prescribed forward speed |
| Ride comfort | `V01` · Quarter car | Linear sprung and unsprung masses |
| Wheel contact | `W04` · Six-degree-of-freedom body with four wheel speeds | Compliant contact without impacts or wheel lock |
| Heavy vehicles | `A05` · Multi-axle rigid vehicle | Quasi-static load transfer |
| Tracked vehicles | `B06` · Distributed soil shear | Prescribed belt speeds |

For the mechanics behind these models, see Rajamani (2012) on handling and roll dynamics and Wong (2009) on wheel and track interaction with deformable terrain.

The [scenario inventory](docs/scenario_scope.csv) distinguishes the available road and terrain models from proposed extensions. Its 31 entries describe requirements at different stages of development.

## Installation

Use Python 3.10 or later and PyTorch 2.1 or later. To install from a local checkout, run the following commands in a virtual environment.

```bash
git clone https://github.com/INNOVAUTO/VehPhys.git
cd VehPhys
python -m pip install -e .
```

If you already extracted the source archive, run only the last command from the directory containing `pyproject.toml`.

## Quick Start

How sensitive is body roll to steering at 12 m/s? This example holds the steering angle at 0.025 rad for 0.2 seconds and computes the derivative of the final roll angle with respect to that constant input.

```python
import torch
from vehphys import get_model

model = get_model("D08")
print(model.states, model.inputs)

# Lateral velocity, yaw rate, roll angle, roll rate
x0 = torch.zeros(4, dtype=torch.float64)
steer = x0.new_tensor(0.025, requires_grad=True)
command = torch.stack((steer, x0.new_tensor(12.0)))
trace = model.rollout(x0, command.repeat(20, 1), dt=0.01)

if not trace.valid.all():
    raise ValueError("The trajectory left the model's operating range.")

roll = trace.x[-1, 2]
sensitivity, = torch.autograd.grad(roll, steer)
print(f"Final roll angle: {roll.item():.6f} rad")
print(f"Steering sensitivity: {sensitivity.item():.6f} rad/rad")
```

The sensitivity is local to this maneuver. Check the [model equations](docs/toolkit.md) before interpreting gradients near contact changes, saturation or terrain cell boundaries.

## Interactive Visualization

Open `index.html` from the extracted files. Select **Open vehicle replay** and press **Play**. Drag the time slider to inspect a single frame.

| Local page | What to explore |
| --- | --- |
| `chassis.html` | Body motion, wheel speeds, contact loads and state layouts |
| `stage04.html` | Swept paths, payload and axle loads |
| `stage05.html` | Road elevation, friction changes and split-friction braking |
| `audit.html` | Measurement coverage, errors and model limitations |

The pages replay saved simulations. Selecting another model in the catalog changes the reference information. To generate new trajectories, use the Python API.

## Applications

Compare vehicle configurations, test controllers or study how parameters affect a maneuver. The [driving environment](vehphys/driving.py) and [world model example](vehphys/world.py) show how downstream learning systems can call the dynamics library.

## Validation

Verification includes step-size studies, independent numerical comparisons and gradient checks. Yaw-rate comparisons use recorded maneuvers from ReV-StED (Kalyanasundaram et al., 2025). Pressure–sinkage and shear comparisons use the Cullinan sand measurements (Kruger, 2025). Matched vehicle measurements are still missing for D08, W04, the special vehicle configurations and extreme environments.

See the [validation guide](docs/validation.md) for reproducible tests, Windows compatibility and evidence limits. The default parameters are illustrative. VehPhys is research software and has no vehicle safety certification.

## Documentation

- [User guide and equations](docs/toolkit.md)
- [Wheel dynamics](docs/wheels.md) and [special vehicles and terrain](docs/extensions.md)
- [Measurement protocols](docs/measurements.md) and [remaining work](docs/backlog.csv)
- [Contributing](CONTRIBUTING.md) and [security policy](SECURITY.md)

## Citation

Dong, H. (2026). *VehPhys: A vehicle dynamics library for physics-based design and simulation* (Version 1.3.0) [Computer software]. GitHub. https://github.com/INNOVAUTO/VehPhys

[Software citation metadata](CITATION.cff) · Cite the upstream datasets separately when reporting results based on their measurements.

## References

Baydin, A. G., Pearlmutter, B. A., Radul, A. A., & Siskind, J. M. (2018). Automatic differentiation in machine learning: A survey. *Journal of Machine Learning Research, 18*(153), 1–43. https://jmlr.org/papers/v18/17-468.html

Kalyanasundaram, A., Chandra Sekaran, K., Lange, M., Stäuber, P., Utschick, W., & Botsch, M. (2025). *Real-world vehicle state estimation dataset (ReV-StED)* (Version 1) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15270060

Kruger, R. (2025). *Multi-scale Cullinan sand (fine sand) dataset, comprising of 18 triaxial, 6 bender-element shear wave tests, and 52 in-situ field Bevameter plate-sinkage and in-situ shear tests* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17584463

Rajamani, R. (2012). *Vehicle dynamics and control* (2nd ed.). Springer. https://doi.org/10.1007/978-1-4614-1433-9

Wong, J. Y. (2009). *Terramechanics and off-road vehicle engineering: Terrain behaviour, off-road vehicle performance and design* (2nd ed.). Butterworth-Heinemann. https://shop.elsevier.com/books/terramechanics-and-off-road-vehicle-engineering/wong/978-0-7506-8561-0

## License

The original software and accompanying documentation use the [MIT License](LICENSE). See [copyright and artwork terms](COPYRIGHT.md) and [third-party notices](third_party/README.md) for exclusions and attribution.
