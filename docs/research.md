# Experimental models and evaluation protocol

## Decisions

|Experiment|Observation|Decision|
|---|---|---|
|Conditional yaw|The validation set selected the nominal stiffness. Blending increased RMSE by 0.87% and 0.07% against the selected dynamic model.|Keep the dynamic prediction. The blend fails the primary comparison despite beating kinematics.|
|Sand shear stress|All four differences from the fitted exponential reference were below 0.001% in magnitude.|Retain the exponential law. The extra peak parameter has no demonstrated benefit here.|
|Brake response|The 40 s speed and temperature RMSE reductions were 20.11% and 69.18%. Terminal intervention errors fell by 62.67% and 66.71%.|Pass against direct regression in the synthetic experiment. Field performance remains unknown.|

[All comparisons](../research.html) · [Yaw](../reports/multifidelity.json) · [Sand](../reports/contact_fit.json) · [Braking](../reports/thermal_world.json)

These experiments extend the working source tree after the 1.2.0 snapshot. They do not change the 23 registered state layouts. All benchmark comparisons are retrospective. The release data have been inspected previously. The acceptance rule is applied to each prespecified metric before rounding. For positive baseline error B and candidate error C, pass only if 100 C < 95 B. Missing baselines are unassessed. A successful numerical check alone never establishes superiority.

## 1. Differentiable multi-fidelity vehicle dynamics

The question is whether combining steady kinematic yaw with a two-state transient response improves conditional prediction. The two models are evaluated together, so there is no inference speedup claim. See [Kong et al., 2015](https://www.research-collection.ethz.ch/items/fc80b713-96b1-43f3-b546-3fc0a5eb500b) for the context of comparing kinematic and dynamic models.

Let x = (v_y, r), measured longitudinal speed U > 0 and effective road-wheel steering δ = gθ + b₀. Front and rear tire forces are Ff = Cf[δ − (v_y + ar)/U] and Fr = Cr(br − v_y)/U. Then m(dv_y/dt + Ur) = Ff + Fr and Iz dr/dt = aFf − bFr. With T = bCr − aCf, substitution gives

    A = [[−(Cf+Cr)/(mU), T/(mU) − U],
         [T/(Iz U), −(a²Cf+b²Cr)/(Iz U)]]
    B = [Cf/m, aCf/Iz]ᵀ
    (I − Δt A/2) x_mid = x + Δt Bδ/2
    x_next = 2 x_mid − x

The discrete map is differentiable for nonsingular midpoint systems. A finite difference test uses gradients through the update and output blending. The reference for the integration order test is the exponential of the augmented affine generator. The low-fidelity output is Uδ/(a+b). A logistic weight σ(w₀ + w₁(U−15)/10) multiplies the difference between dynamic and kinematic yaw. This construction preserves the two predictions as bounds. It cannot correct a shared bias outside those bounds. It does not switch full vehicle states.

[ReV-StED](https://doi.org/10.5281/zenodo.15270060) files 1–4 fit separate steering maps for each candidate using linear superposition. File 5 selects a common multiplier for both cornering stiffnesses in {0.5,0.75,1,1.25,1.5,2}. Fit the gate on files 1–4 after selection. Score files 6 and 7 separately using exactly the [existing eligibility rules](measurements.md). Primary benchmarks are the selected dynamic model and the separately fitted kinematic model. The nominal stiffness case is an ablation. The measured speed sequence is available to every method. This is not a full trajectory forecast.

## 2. Differentiable vehicle–terrain interaction

The [Cullinan sand](https://doi.org/10.5281/zenodo.17584463) curves are evaluated at one nominal normal stress. The reference is the fitted Janosi–Hanamoto law, rather than an uncalibrated parameter set. An experimental nonnegative excess stress P q exp(1−q) permits a peak and subsequent decay. With q = j/K and residual strength S, the stress is

    τ = S(1 − exp(−q)) + P q exp(1−q)
    dτ/dj = [S exp(−q) + P (1−q) exp(1−q)] / K

Setting P to zero recovers the reference. The model matches zero stress at zero displacement and approaches S at large displacement. K and S are effective parameters. Cohesion and friction angle cannot be separated. Each fold fits three complete curves and holds out one entire curve. Both methods weight trials equally. The three initial lengths for the extended fit are 1, 5 and 20 mm. Primary metric is stress RMSE in kPa per held-out trial.

For a uniform straight contact patch of area A, length L and driven slip s, use j = s x. With Q = sL/K, integrate to obtain

    F = A { S[1 − (1−exp(−Q))/Q] + P e [1−(1+Q)exp(−Q)]/Q }

The removable limit is zero at Q = 0. The implementation uses midpoint quadrature to support differentiable integration. Check thrust and its slip derivative against the analytical integral at 3% slip, L = 1 m and A = 0.25 m². The data validate stress only. Track thrust, material transport, layered ground and planetary soil require independent experiments.

## 3. Physics-constrained world models

Use action-conditioned rollouts of a 60 t downhill vehicle. A direct model learns two state increments. A constrained model learns a scalar friction force and imposes momentum and brake heat balance. Both regressions use the same 8,000 synthetic transitions, normalized speed, temperature, retarder share, grade, quadratic features, a temperature hinge and ridge penalty 10⁻⁵. The constrained target is inferred from the training velocity increment. It does not require privileged force labels.

Let D be downhill force after rolling resistance and retarder action. Clip predicted friction F to [0,min(D,65000 N)]. For interval h = 0.5 s, mass m = 60000 kg, heat capacity C = 180000 J/K, conductance H = 250 W/K and ambient Ta = 25 °C,

    v' = v + h(D−F)/m
    Δx = h(v+v')/2
    T' = (CT + FΔx + hH Ta)/(C + hH)

This is trapezoidal distance with implicit cooling. Known mass, heat capacity and cooling are extra physical information supplied only to the constrained model. For the direct model, infer equivalent friction from predicted speed before checking the heat residual. Gradient checks exclude switching boundaries. The regression is a learned reduced-order transition model with fully observed states. No perception or latent-state learning is claimed.

The simulator generates matched disturbances for 12 held-out seeds. Retarder shares 0, 0.4 and 0.8 follow a common 10 s initial history. No measured state resets occur during the 40 s rollout. Score speed and temperature RMSE across all samples and terminal errors of the paired 0.8 minus 0 interventions. These synthetic tests check consistency with the generating equations. There is no instrumented brake temperature record or safety certification.

## Reproduction

Run the following from the project root in the scientific Python environment. Only the multi-fidelity fit needs local ReV-StED recordings. See [data instructions](measurements.md) for provenance and exclusions.

    python -m validation.multifidelity
    python -m validation.contact_fit
    python -m validation.thermal_world
    python -m pytest -q validation/research_checks.py

The development scripts and aggregate reports are separate from the immutable 1.2.0 distribution.
