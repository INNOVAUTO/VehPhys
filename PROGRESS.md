# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

## Second study

[Comparison tables](second_study.html) · [Derivations and decisions](docs/second_study.md) · [First study](docs/research.md)

- The dynamic and kinematic feature model passed the fitted dynamic comparison on both passenger vehicle files. The incremental contribution of kinematic correction was inconsistent.
- The zero-observation soil model did not meet the threshold. Use partial calibration only when new specimen measurements are available.
- The identified brake limit restored the matching synthetic law. The shifted-onset tests are sensitivity checks only.
- Keep the 1.2.0 archive frozen. Use validation.study_delivery for verification and packaging after all checks. The study code is separate from the original wheel.

## VehPhys 1.2

The previous extracted archive passed 141 tests with one optional reference skipped. The new rolling model has seven targeted checks. Separate steering calibration on the kinematic reference gives retrospective D01 yaw RMSE reductions of 25.34% and 31.17%. New illustrations retain the measured simulation coordinates and swept polygons. Source verification can be repeated with python -m validation.release120 after packaging.

# 开发进度

[路线](ROADMAP.md) · [任务](TASKS.md) · [成熟度](MODEL_STATUS.md) · [实验](VALIDATION.md)

|阶段|进度|证据及剩余事项|
|---|---|---|
|01|■■■■■■|[推导与矩阵](docs/stages/01.md) · [迁移结果](reports/migration.json)。43 项回归通过 (local archive)，01.6 已验收|
|02|■■■■■■|[独立对照 23 组](docs/stages/02-order.md) · [轨迹与相平面](stage02.html) · 57 项回归 (local archive)|
|03|■■■■■■|[轮胎](docs/stages/03-tires.md) · [联合验证](docs/stages/03-system.md) · [轮荷曲线](stage03.html) · 67 项回归 (local archive)|
|04|■■■■■■|[构型与偏载](docs/stages/04-special.md) · [交互扫掠](stage04.html) · 80 项回归 (local archive)|
|05|■■■■■■|[道路与地表](docs/stages/05.md) · [能力边界](docs/stages/05-coverage.md) · [交互热图](stage05.html) · 88 项回归 (local archive)|
|06|■■■■■■|[验收与限制](docs/stages/06-gate.md) · [交互对照](stage06.html) · 页面测试 (local archive) · 101 项回归 (local archive)|
|07|■■■■■■|[实测辨识](docs/stages/07.md) · [车辆回放](lab.html)|
|08|■■■■■■|[梯度与吞吐](docs/stages/08.md) · [车辆回放](lab.html)|
|09|■■■■■■|[闭环对照](docs/stages/09.md) · [车辆回放](lab.html)|
|10|■■■■■■|[世界分支](docs/stages/10.md) · [车辆回放](lab.html)|
|11|■■■■■■|[离线车辆回放](docs/stages/11.md) · [车辆回放](lab.html)|
|12|■■■■■■|[本地交付](docs/stages/12.md) · [车辆回放](lab.html)|

## 本地研究交付

12 段工作项已执行，72/72。勾选代表完成相应研究、实现或评估，失败工况和未部署接口见 [ISSUES](ISSUES.md)。[安装与复现](README.md) · [验收](docs/stages/12.md) · 回归 (local archive)。定时任务按用户要求删除。未公开发布，原有 0.1 和 0.3 发行保留。

1.1 follow-up: [English inventory and audit](AUDIT.md). The prior checklist counts work items. Read the audit for model-specific evidence and outstanding gaps. No scheduler is active.
