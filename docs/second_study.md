# Second study · transfer, calibration and physical constraints

These experiments are development additions to the frozen VehPhys 1.2.0 release. They revisit previously inspected test data. They are retrospective and cannot be treated as blind confirmation. The numerical acceptance rule is unchanged. For each primary comparison, 100 times the candidate RMSE must be strictly less than 95 times the reference RMSE before rounding. Results from different files, units and observation budgets are never averaged to obtain acceptance.

## Conditional yaw response

**Decision.** Validation selected the full 24-column model. The fitted dynamic RMSE fell from 0.004049 to 0.003137 rad/s on file 6 and from 0.018352 to 0.007237 rad/s on file 7. Reductions of 22.54% and 60.56% pass the original comparison on both files. Within-record block intervals were 10.97–32.64% and 51.63–64.89%. A separate attribution question remains. Removing the kinematic correction while keeping the same dynamic features gives 0.003153 and 0.007721 rad/s. The incremental benefit of that correction is only 0.53% and 6.27%. A claim that the fusion term alone consistently exceeds 5% is unsupported.

[First study](research.md) · [Data and exclusions](measurements.md) · [All validation candidates](../reports/yaw_residual.json)

The previous logistic gate could interpolate only between two predictions. If both miss on the same side, every convex mixture preserves at least the smaller absolute error. The gate also had no memory of steering reversals. Neither argument proves steering hysteresis in a particular car. The following regressors test whether time-dependent steering history carries useful information.

Use steering-wheel angle θ in radians and measured longitudinal speed U in m/s. At 50 Hz define u = θ − 0.19 and p = (U − 15)/10. The fixed centering constant is close to the neutral steering angle inferred from the previous training fit. The two filters satisfy

    f(k) = 0.55 f(k−1) + 0.45 θ(k)
    l(k) = 0.88 l(k−1) + 0.12 θ(k)
    h(k) = f(k) − l(k)

Initialize both filters at the first input of each window. No observed yaw rate enters the predictors. The basis is

    φ = [u, 1, pu, p, h, ph, u|u|, u², p²u, p², θ−f, tanh(6h)].

Feed δ = φ·wD to the original fixed-stiffness implicit midpoint single-track update. The optional direct correction is U(φ·wK)/2.8. At a fixed measured speed sequence the dynamic map is linear in steering. With a zero initial dynamic state, superposition produces an equivalent design matrix whose first 12 columns are the dynamic responses to the individual basis functions. The last 12 are the instantaneous kinematic responses. The implementation in vehphys/identified.py uses one two-state recursion at inference. The direct correction modifies the observed yaw output only. It must not be integrated as a new full chassis dynamics model without checking state consistency.

Scale each training column by its root mean square. Solve (XᵀX/N + λI)w = Xᵀy/N and undo column scaling. Fit on files 1–4. Choose the feature subset and λ by file 5 RMSE. Compare on files 6 and 7 against the fitted dynamic model, fitted kinematics and the earlier convex blend, using the same 75 scored samples per 101-sample window. The constant two-column fit must reproduce the original dynamic RMSE to 10⁻¹⁰ rad/s. In a separate test, compare the inference recursion with the entire superposition matrix. The block intervals resample contiguous groups of approximately ten retained windows, 2,000 draws. They describe sensitivity within a recording, not independent car-to-car variation. Filtering eligibility can leave time gaps.

## Sand shear transfer

**Decision.** No tested zero-observation replacement passed all four folds. Generalizing the exponent changed RMSE by +1.04%, −8.05%, +4.28% and +3.82% in reduction units. Density weighting reduced one error by 15.90% but increased another by 484.43%. The small denominator in that fold matters. The pooled error there was about 1.38 kPa. Keep the original exponential law for uncalibrated transfer.

For a 10 mm calibration prefix, the regularized fit reduced suffix RMSE by 41.05–88.34% relative to the pooled model and by 71.70–83.32% relative to prefix-only calibration. All eight comparisons exceed 5%. This is evidence for calibration on the four available curves only. Neither the density experiment nor the prefix experiment is an independent test of a new soil type.

[First study](research.md) · [Source and license](measurements.md) · [All held-out fits](../reports/shear_transfer.json)

The earlier additional peak coefficient converged near the zero boundary. One preparation reaches about 52 kPa at 10 mm while two others are still below 30 kPa. A common pressure and displacement do not describe preparation state. A universal peak term cannot recover a missing covariate.

**Zero observations from the new specimen.** Fit a generalized mobilization law τ = S[1 − exp(−(j/K)ⁿ)] to the other three complete curves. S and K are positive, with 0.25 ≤ n ≤ 3. At n = 1 this is the fitted Janosi–Hanamoto reference. The derivative for j > 0 is S n (j/K)ⁿ⁻¹ exp(−(j/K)ⁿ)/K. At j = 0 and n < 1 the right derivative diverges. The zero-value branch in code is a numerical convention. Score the complete unseen curve, with no specimen-specific information. This remains the original primary task.

**Prefix calibration.** This is a separate identification task. Use only observations at j < 10 mm on the held-out specimen, score 10–40 mm. Do not compare this score directly to zero-observation errors over the full curve. Use S in kPa and K in mm for fitting. From the three complete training curves obtain pooled estimates S₀ and K₀. Minimize

    mean[(τ(j) − y)²] / 2² + ((S − S₀)/5)² + (log(K/K₀)/0.8)².

The first term treats the correlated prefix as a single source of evidence. These regularization scales are design choices, not measured noise variances. When j ≪ K, τ ≈ j S/K, so the prefix alone can identify a slope while leaving the plateau poorly determined. Regularization limits this ambiguity. Compare with both the pooled reference and an unregularized fit to exactly the same prefix, all on the same suffix. Prefix lengths 5, 15 and 20 mm are sensitivity checks. No shear curve establishes whole-vehicle drawbar pull.

**Density metadata.** As an exploratory test, weight training specimens by exp(−0.5 [log(ρᵢ/ρ)/h]²), with relative bandwidth h = 0.05. The offline table uses independently measured density in kg/m³ from the [Cullinan export](https://github.com/RayKruger/cullinan-sand-dataset). Two known training densities remain when a known density is held out. Omit missing training density for this local fit. With missing target density, use the original pooled model exactly. For each log K, eliminate S by weighted least squares before minimizing the scalar residual. The 0.025 and 0.10 bandwidth trials are auxiliary. No specimen label is used for numerical prediction. Three densities cannot establish a population law.

## Brake fade and counterfactual rollouts

**Decision.** Of 8,000 samples, 952 were capacity limited. The fitted parameters were 45,500 N at 400 °C and −195 N/°C. Nominal agreement is at numerical precision because the teacher has the same active branch. When the true onset was shifted by ±20 °C, the eight auxiliary reductions ranged from 16.01% to 77.65%. The mean terminal temperature derivative with respect to a common action multiplier was −26.44805840 °C, versus −26.44805838 °C by central differences. The synthetic teacher is not an independent hardware benchmark.

[First study](research.md) · [Capacity results](../reports/capacity.json)

An applied force equal to the request provides only a lower bound on available capacity. Estimating a smooth force from both limited and unlimited samples can blur their boundary. With residual braking demand D after the retarder, estimate F = D − m(v′−v)/Δt. Use the samples with v′−v > 10⁻⁷ m/s to fit the active capacity branch F = b₀ + b₁(T−400) by least squares. At inference apply min(D, clip(b₀ + b₁(T−400), 0, 65000)) and the original heat and momentum balances. The inferred coefficients have units N and N/°C.

Use the same 8,000 training transitions, same 12 test seeds, same 36 counterfactual branches and same initial states as the previous constrained regression. Reuse its saved coefficients. Compare speed and temperature errors over 40 s and terminal effect errors for the 0.8 versus 0 retarder intervention. The nominal synthetic teacher contains a linear active branch, so close recovery is a structural correctness check. The ±20 °C onset shifts are sensitivity tests without retraining. Their reference is a shifted analytical capacity law. No noise, instrument lag or field braking data are represented. Gradients apply inside the active branch only.

## Reproduction

Run from the project root using the environment and data specified in the [measurement protocol](measurements.md). Preserve the historical reports because these experiments check them and reuse the earlier fits.

    python -m validation.yaw_residual
    python -m validation.shear_transfer
    python -m validation.density
    python -m validation.capacity
    python -m pytest -q validation/identified_checks.py validation/research_checks.py

The web results include aggregate measurements and coefficients only. Raw vehicle CSV files are excluded. Original code and figures are attributed to Haoxuan Dong. See [copyright](../COPYRIGHT.md) and [third-party data credits](measurements.md).
