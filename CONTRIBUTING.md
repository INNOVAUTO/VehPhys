# Contributing to VehPhys

Describe the physical problem, references, assumptions, units, coordinate frame, state order and validity range. Explain any nonsmooth branches. Include a reproducible example, a failing input and an independent numerical reference. Update the model registry and user guide when interfaces change.

Run `python -m pytest -q` and `python -m validation.offline` from the repository root after installing the validation dependencies. Check the affected replay at desktop and phone widths.

Submit only material you have the right to contribute under the project license. Identify upstream terms and data transformations. Exclude private measurements, location data, credentials, caches and build products. Follow the [security policy](SECURITY.md) for vulnerabilities.
