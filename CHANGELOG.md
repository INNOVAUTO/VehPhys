# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

## 1.2.0

Added torque-driven wheel groups, combined-slip power checks, a fitted kinematic reference, an original vector logo and revised vehicle illustrations. The 23 registered layouts remain compatible. See docs/wheels.md for scope and limitations.

# 变更

2026-12-27 13:00:08（UTC+8）首次自动续做已接管，核对第 02 段后台测试和可视化，接手 02.2–02.6。

2026-12-27 手动推进第 02 段，补充曲面坐标、极坐标速度转换、倒车分支、刚体动力学、稳态及模态对照、交互轨迹。等待综合回归与 UI 验收。

v0.1 保留原交付包。开发分支建立 12 段、72 项任务及分级验收。

开发分支拆分 registry、equations、solvers 并保留 core 接口。新增 frames、独立 CTRA 解析公式和模型卡生成器。未更新发行包。

第 01 段验收关闭，进入 02.1，G04 专项通过。

首次自动续做已核对交互、全部 201 帧、解析稳态和无阻尼特征方程。发现旧空间算例报告异常，修订惯量分解并提交复测。待核对日志，下一步收尾 02 并推进 03.1。

2026-12-27 13:30:37（UTC+8）自动接手 02 完整回归、逐方程数值复核与 03 轮胎研究。

13:30 自动续做完成刷子力 100 点闭式对照和空间专项复核，新增 23 模型独立数值基准，下一项检查完整回归。

手动核验于 13:38 启动。修正 V01 独立参照后 23 组通过，新增两项尺度测试，02 共 57 项回归。03 加入低速接触、动态轮荷、执行器、热与能量账及交互回放。科研版 v0.3.0 共 67 项本地回归。下段 04。

手动推进完成 v0.3.0 解压测试。开发分支新增多轴静态分载及偏置多挂运动学，04.1–04.2 完成。下一项 04.3。

2026-12-27 14:00:36（UTC+8）自动接手 04.3 港口、矿山案例和特种车辆拓扑。

14:00 自动续做完成 04.3–04.6，新增专用构型、偏载与多车型离散扫掠，80 项通过。下一项 05.1。

2026-12-27 14:30:37（UTC+8）自动接手 05.1–05.2，场景能力证据与四轮地面采样。

14:30 自动续做完成 05 降阶试验。新增 W01/W02 可选逐级道路采样、压沉与剪切历史、气候代理、能力矩阵和七层热图。88 项通过，下一段 06。

2026-12-27 15:00:37（UTC+8）自动接手 06.1–06.2，复核接口、工具链及原生对照。

2026-12-27 15:11 完成 06.1–06.2。CommonRoad 9 组、LFDM 原生函数与 300 点回放已运行，90 项回归通过。06.3 已取得并校验 PyChrono 包。

2026-12-27 15:30 自动续做 06.3。[Chrono 刚性与 SCM](docs/stages/06-chrono.md) 7 组起步、2 次落座，动态冲量通过，静载残差 0.338% 超过 0.1%。回归 92 项通过 (local archive)，不含静载验收。

2026-12-27 16:00 自动续做完成 [06.4 六项选型与本地探测](docs/stages/06-interfaces.md)及 [06.5 同动作轨迹与耗时](docs/stages/06-matched.md)。六项可选引擎或接口未联机。三条 ST 与 D01 等价轨迹各 200 步，六列最大绝对差低于 10⁻⁹。98 项回归 (local archive)通过，06.6 静载未验收。

2026-12-27 16:30 自动完成 [06.6 接触与土槽](docs/stages/06-gate.md)。12 项台架、2 次整车静载、3 档 SCM 网格。限定地块质量的平均支承力偏差 0.00834% 和 0.00842%。101 项回归 (local archive)通过。Edge 沙箱启动超时，停止阻塞进程后在本机无头重测，3 种宽度、9 工况、2 模式和 3 新面板通过 (local archive)。开始 07.1。

16:48 推进 07.1。Mendeley 返回 403，改用 [ReV-StED](docs/stages/07-data.md)。已启动下载与逐文件校验，查看 日志 (local archive) 和 reports/revsted07_verified.json。先查进程及 exit 状态，避免重复下载。只有七份通过后才确认该批完整。

2026-12-27 按用户要求取消定时任务，连续完成 07–12。本地 v1.0.0 研究交付。7 份实车记录、D01 两次独立留出、四后端求导、14 组闭环、3 个热分支、离线回放、Notebook、111 项工作区测试、持续 10000 步与独立 wheel 导入。[逐段证据](PROGRESS.md) · [复现与边界](docs/stages/12.md)。

1.1.0 adds heavy vehicles, track shear, terrain profiles, low-speed steering, sensitivity studies and an English audit. The original 1.0.0 archive is preserved. No change to the 23 registered step layouts.
