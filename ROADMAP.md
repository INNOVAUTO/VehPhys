# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

# VehPhys 开发与交付计划

[任务](TASKS.md) · [进度](PROGRESS.md) · [成熟度](MODEL_STATUS.md) · [验证](VALIDATION.md) · [决策](DECISIONS.md) · [缺口](ISSUES.md) · [变更](CHANGELOG.md)

原型基线为 v0.1。01–03 交付科研版 v0.3，04–07 为物理版 v0.7，08–10 为算法候选版 v0.9，11–12 为 v1.0。各段依次集成，独立的资料、数据与验证工作可提前开展。交付指本地可安装包和可复现资料。未经许可不对外发布。

|段|主题|依赖|交互或图形证据|验收条件|
|---|---|---|---|---|
|01|统一内核|v0.1|模型证据矩阵|23组布局无遗漏且旧API回归通过|
|02|车辆模型|01|轨迹与相平面对照|逐一报告有效域、收敛阶和独立参照差异|
|03|轮胎与执行器|02|轮胎力与轮荷曲线|检查零载、零滑移、极限力及能量残差|
|04|多车型|03|构型与扫掠轨迹|每类车型有可复现实例及约束报告|
|05|道路与介质|04|轮迹与沉陷地图|左右镜像、重力缩放、分支隔离及回滚可测|
|06|跨保真验证|05|多保真误差带|区分调用探测、联合运行与实测证据|
|07|数据与辨识|06|实测残差分箱|主力实车模型达到M5，缺数据项保留研究标签|
|08|求导与性能|07|误差与吞吐量图|按精度、批量和设备报告梯度差异及耗时|
|09|驾驶算法|08|奖励与越界回放|相同初态、观测、预算下可复跑且无真值泄漏|
|10|世界模型与智能体|09|反事实轨迹树|同种子重放一致且拒绝越权动作|
|11|交互平台|10|联动时间轴|图形与原始数据逐点一致并可离线访问|
|12|工程与发布|11|发布验收看板|核心M4，主力M5，各场景有实例或明确边界，公开发布另行授权|

每段第六项须补齐来源、符号、推导、假设、试验命令、反例、原始结果和可视化。各段文档存 docs/stages，数值输出存 reports。验收须逐项提供证据，失败项在 ISSUES 留下最小反例和恢复条件，依赖受阻时推进独立任务。更改实现需重跑相关测试。公开数据与仿真独立标记。旧版本结果保留在 dist。

重新开始时先核对额度、当前任务与在运行的实验。更新 TASKS 勾选和证据路径，再同步 PROGRESS、VALIDATION 和 CHANGELOG。每段复核本表门槛，未达标不得升级版本。
