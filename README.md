![VehPhys](viewer/vehphys.svg)

# VehPhys: A Vehicle Dynamics Library for Physics-Based Design and Simulation

**Version 1.3.0**

Download and extract the repository or web archive first. Open [index.html](index.html) directly in a browser. No Python installation, server or network connection is required for the replays and summary tables. The [chassis page](chassis.html) shows wheel loads, wheel speeds, body response and the exact ordered states and commands of 34 model IDs.

[User guide and equations](docs/toolkit.md) · [Model inventory](docs/model_scope.csv) · [Scenario inventory](docs/scenario_scope.csv) · [Priority checklist](docs/backlog.csv) · [Validation](audit.html)

![Vehicle replay on a graded road](reports/car1.png)

## Python library

Use Python 3.10+ with PyTorch 2.1+ from the source root. For offline regression tests with the scientific dependencies installed, run `python -m pytest -q`. To install those dependencies, use `python -m pip install -e ".[validation]"`.

```python
import torch
from vehphys import get_model

model = get_model("D08")
x = torch.zeros(4, dtype=torch.double)
u = x.new_tensor([.025,12.], requires_grad=True)
trace = model.rollout(x,u.repeat(20,1),dt=.01)
assert trace.valid.all()
print(model.states, trace.x[-1])
print(torch.autograd.grad(trace.x[-1,2],u))
```

The original 23 fixed layouts still support step, rhs, rollout and linearize. Use get_model for the full 34-ID interface. These are overlapping sets and include reduced models. The [vehicle replay](lab.html) includes optional controller and braking demonstrations. The [first](research.html) and [second](second_study.html) studies are downstream applications.

Run python -m validation.chassis130 and python -m viewer.chassis to reproduce the chassis results. The browser archive is built by python -m validation.offline. Release engineering scripts requiring historical datasets and prior distributions have separate prerequisites.

## CPU verification

Run **python -B -m validation.cpu_check** from the repository root. This starts fresh processes with fault reporting enabled, checks native diagnostics even on a zero exit code and runs pytest. In the one-thread configuration it also compares four concurrent Python workers against serial road grids, trajectories and gradients with zero numerical tolerance.

On Windows the supported test configuration uses one intra-op thread per worker. For applications, set both variables before importing PyTorch in a new PowerShell session.

~~~powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
python -B -m validation.parallel_cpu
~~~

The library does not modify global thread settings. To test native parallelism explicitly, run **python -B -m validation.cpu_check --threads 4**. On the review host, a standalone double-precision torch.full operation with 129 by 257 elements reproduced Windows access-violation diagnostics under the fault handler on PyTorch 2.12 development and 2.8 CPU builds. No VehPhys import was needed. The process completed and the array values were correct. The underlying native cause remains unresolved. Avoid multi-threaded operators on affected hosts. Linux CI also exercises four intra-op threads.

For an optional Windows comparison, use **python -B -m validation.cpu_check --conda-openmp --threads 4 20** in a dedicated Conda environment with intel-openmp 2025.0.0 build haa95532_1164. The launcher checks the DLL digest before loading it in a fresh child process. No DLL is included or replaced. This is a host-specific diagnostic, not a requirement for using VehPhys.

To compare a release with an unmodified checkout, run **python -B -m validation.release_check PATH_TO_RELEASE** with all three assets and SHA256SUMS in that directory. Use the exact source ZIP contents for byte comparisons, since Git can translate line endings on checkout.

## Evidence and licensing

Use SI units and radians. See [measurement protocols](docs/measurements.md) and [third-party notices](third_party/README.md). The default parameters are illustrative. Vehicle-level measurements do not cover the special vehicles or W04. No safety or production deployment claim is made. Original software and documentation use the [MIT License](LICENSE). See [contributing](CONTRIBUTING.md), [security](SECURITY.md) and [citation metadata](CITATION.cff).

[Copyright notice](COPYRIGHT.md) · Department of the Built Environment, National University of Singapore · donghaox@foxmail.com
