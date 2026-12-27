# Verification and validation

[Back to VehPhys](../README.md) · [Model equations](toolkit.md) · [Measurement protocols](measurements.md)

## What the evidence supports

| Question | Evidence | Limit |
| --- | --- | --- |
| Do the equations produce the expected response? | [Analytical checks and time-step comparisons](toolkit.md) | Agreement is specific to the chosen equations, inputs and parameters. |
| Do derivatives agree with numerical estimates? | [Gradient checks](extensions.md) | Check smooth branches separately. Switching surfaces may require one-sided derivatives. |
| Do predictions agree with recorded vehicle motion? | [Yaw-rate replay](measurements.md) (Kalyanasundaram et al., 2025) | The records cover selected maneuvers and operating ranges. Reused test records do not establish generalization to another vehicle. |
| Do the soil laws reproduce laboratory measurements? | [Sand tests](measurements.md) and [transfer study](second_study.md) (Kruger, 2025) | Plate and shear tests alone cannot establish full-vehicle traction on snow, mine roads or planetary soil. |

See the [model inventory](model_scope.csv) for implementation status. D08, W04, the special vehicle configurations and extreme environments still lack matched vehicle measurements.

## Reproduce the checks

From a checkout or an extracted source archive, install the validation dependencies in a virtual environment.

```bash
python -m pip install -e ".[validation]"
python -B -m validation.cpu_check --threads 1
python -B -m validation.study_checks
```

The first check launches fresh Python processes with fault reporting enabled. It verifies the requested thread count, exercises a road grid, compares four concurrent Python workers with serial execution and runs pytest. The comparison requires identical terrain heights, states and steering gradients. The study checks verify data splits and matched reference metrics.

For the independent VDSim comparison, the separately obtained wheel must match the [dependency manifest](../third_party/sources.json). Without it, the optional test skips. See the [upstream notices](../third_party/README.md).

### CPU verification

`python -B -m validation.cpu_check` defaults to one intra-op thread on Windows and runs one and four threads on other platforms. Use `--threads 1 4` to request both explicitly. Before the first tensor operation, the launcher compares the initial PyTorch thread count with the requested count. If the two differ, it calls `torch.set_num_threads` and checks the effective count again. The probe and pytest share that interpreter. A remaining mismatch or a native access-violation diagnostic fails the check, even if the child exits successfully.

A [GitHub Actions run on Ubuntu with Python 3.10](https://github.com/INNOVAUTO/VehPhys/actions/runs/52112894237/job/161139764957) passed the single-thread suite, then reported two PyTorch threads when four were requested. The previous launcher stopped at that initial mismatch. Current logs show initial, requested and configured intra-op thread counts. They describe the PyTorch thread pool, not the number of physical cores.

### Windows and Intel OpenMP

For independent workloads on affected Windows hosts, open a new PowerShell session and run the following before importing PyTorch.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
python -B -m validation.parallel_cpu
```

This permits four concurrent Python workers with one intra-op thread each. The library leaves global thread settings unchanged.

On the review machine, a standalone `torch.full((129, 257), 0.85, dtype=torch.float64)` operation produced Windows access-violation diagnostics under the Python fault handler in PyTorch 2.12 development and 2.8 CPU builds. The process exited successfully and the values were correct. The diagnostic also occurred without VehPhys. The underlying runtime cause remains unresolved.

For an optional comparison, use a dedicated Windows Conda environment containing Intel OpenMP 2025.0.0, build `haa95532_1164`.

```powershell
python -B -m validation.cpu_check --conda-openmp --threads 4 20
```

The [Windows launcher](../validation/windows_openmp.py) checks the SHA-256 digest of `Library/bin/libiomp5md.dll` and loads it in a fresh process before importing PyTorch. No DLL is shipped or replaced. This option applies only to the specified build.

The original 1.3.0 Windows review recorded 189 passes and one optional skip at each of 1, 4 and 20 threads. The 4- and 20-thread runs used the pinned Conda runtime. These results describe that host and configuration.

## Rebuild offline results

Run the following in a working copy. These commands regenerate reports, the chassis page and the offline web archive.

```bash
python -B -m validation.endurance12
python -B -m validation.chassis130
python -B -m viewer.chassis
python -B -m validation.offline
```

Historical studies can require external datasets or prior distributions. Refer to the [measurement protocols](measurements.md) before attempting to reproduce them.

## Verify release files

Use a fresh extraction of the distributed source ZIP. Keep all three downloaded assets and `SHA256SUMS` together. From the extracted source root, run the command below with the path to that directory of assets.

```bash
python -B -m validation.release_check PATH_TO_RELEASE
```

The check compares archive hashes and packaged content with the source files. Git checkout settings may translate line endings, so a checkout can differ byte for byte from the source ZIP.

## References

Kalyanasundaram, A., Chandra Sekaran, K., Lange, M., Stäuber, P., Utschick, W., & Botsch, M. (2025). *Real-world vehicle state estimation dataset (ReV-StED)* (Version 1) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.15270060

Kruger, R. (2025). *Multi-scale Cullinan sand (fine sand) dataset, comprising of 18 triaxial, 6 bender-element shear wave tests, and 52 in-situ field Bevameter plate-sinkage and in-situ shear tests* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.17584463
