# Measured replay and identification limits

[File manifest](../reports/revsted07_verified.json) · [Per-record metrics](../reports/measured.json) · [Training-record influence](../reports/influence.json) · [Threshold experiment](../reports/brake_threshold.json)

Data credit: Abinav Kalyanasundaram, Karthikeyan Chandra Sekaran, Michael Lange, Philipp Stäuber, Wolfgang Utschick, and Michael Botsch, [Real-world Vehicle State Estimation Dataset](https://doi.org/10.5281/zenodo.15270060), CC BY 4.0. [Field definitions](https://github.com/MB-Team-THI/UAHL-RevStED). Modifications include unit conversion, window selection, fitting and aggregation. No geolocation or raw sensor rows are included.

Seven files, 938,324 samples. Each file was checked against its original checksum and the recorded SHA-256. Only time, steering wheel position, longitudinal center-of-gravity velocity, horizontal yaw rate and brake signal enter these analyses. The source has 71 timing gaps in file 5 and two in file 6. No accepted window crosses a gap. Records 1–4 train, 5 validates, 6–7 are held out from fitting. These are reused evaluation records. They are not a blind test of the subsequent hypotheses. No independent vehicle identity or cross-site generalization is assumed.

## Lateral response

Take disjoint 101-point windows with 20 ms sampling and no missing values. Entire-window speed is 5 to below 25 m/s and absolute steering-wheel angle at most 90°. Window eligibility uses the speed history, which matters when interpreting open-loop results. Initialize lateral speed and yaw rate to zero, drop the first 25 predicted steps, score 75. Steering gain 0.061568 and offset −0.011748 rad were identified from the four training files with all vehicle parameters fixed.

|Record|Windows|D01 yaw RMSE|D03 yaw RMSE|Zero yaw RMSE|D03 speed RMSE|
|---|---:|---:|---:|---:|---:|
|6|528|0.00405|0.00430|0.03393|0.257|
|7|117|0.01837|0.01883|0.12403|2.323|

Yaw is in rad/s and speed in m/s. D01 receives measured speed and wheel angle at each interval. Its direct simulation agrees with the original superposition calculation to within 10⁻¹⁰ rad/s in aggregate RMSE. D03 uses only initial speed, the same mapped steering and zero longitudinal axle force requests with the simplified Fiala law and μ=0.9. No selected window failed its validity checks. The two models use different information and cannot be ranked as equivalent forecasting tasks.

D01's window MAE beats a zero-offset 1:16 steering map in 99.2% and 97.4% of the two sets of windows. Omitting one training file at a time gives gains between 0.06115 and 0.06182. These are sensitivity ranges, not population confidence intervals.

## Braking

Take disjoint 26-point windows lasting 0.5 s with starting speed from 5 to below 25 m/s. During the 25 commands require absolute steering angle below 60° and the recorded brake signal at least 1. Reject missing or irregular data. Train with 1,350 windows. Validation has 77 windows. File 6 has none, file 7 has 102. Report all eligible windows without filtering on the final speed.

Fit Fbrake=k times the pressure signal in its recorded units. Estimate mean force demand from m(v₀−v₁)/0.5 minus the average modeled rolling and drag loads on level ground. Fit k by least squares through the origin using training data only. L01 integrates commanded negative force, speed-dependent drag and rolling resistance. No future measured speed is supplied in the test rollout. Effective k=152.07 N per recorded unit. The range after omitting individual training files is 135.56–164.06. No claim of physical hydraulic calibration is made.

File 7 endpoint RMSE is **0.682 m/s** versus 0.992 for coasting and 1.020 for constant speed. The signed mean error is −0.232 m/s. Absolute error improves in only **48/102** windows, and the median paired change is +0.079 m/s. The lower RMSE is driven by the distribution of larger errors. An exploratory nonnegative threshold sweep from 0 through 10 selected zero on file 5 MAE. This model remains a limited benchmark. Propulsion command, road grade, regenerative braking, hydraulic lag and vehicle-specific mass are unobserved or omitted.

No special vehicle, real road profile, soil, snow, floating ice or planetary validation follows from these passenger-vehicle signals.


## Laboratory measurements on sand

The [Cullinan sand dataset](https://doi.org/10.5281/zenodo.17584463) by Ray Kruger and coauthors is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [authors' repository](https://github.com/RayKruger/cullinan-sand-dataset) and [experimental study](https://doi.org/10.1016/j.jterra.2023.06.002). The derived curves in reports/sand.json and audit.html use 1 mm bins and median values. The model predictions and error calculations are additions made for VehPhys. Raw records are excluded.

Run `python -m validation.sand_data` and `python -m validation.sand` from the source root with access to the upstream records. The importer checks file digests, row counts and published downsampled values. The two input files contain 13 plate curves and four shear curves. These are a subset of the dataset.

| Experiment | Calibration | Held-out results |
|---|---|---|
| Plate method 1 | Tests 1–5 | Test 6 pressure RMSE 5.30 kPa, inverse sinkage RMSE 8.62 mm |
| Plate method 2 | Tests 1–3 | Test 4 pressure RMSE 12.83 kPa, inverse sinkage RMSE 2.65 mm |
| Shear at nominal 93 kPa | Three tests per fold | Four held-out stress RMSE values spanning 1.38–14.10 kPa |

Within each plate method, fit p = a(z / 0.04 m)^n over 5–75 mm. Represent the effective modulus by setting kc to zero and kphi to a / (0.04 m)^n. The data used here cannot identify separate cohesive and frictional moduli. The original synthetic parameter set gives pressure errors of 6.14 and 196.95 kPa. For shear displacement j over 0–40 mm, fit the limiting stress and K in τ = τmax (1 − exp(−j/K)). One normal stress cannot separate cohesion from the friction angle. Each trial contributes multiple correlated bins. These tests assess repeatability on one sand under laboratory conditions. They do not establish vehicle drawbar pull, performance on previously disturbed ground or transfer to planetary regolith.
