# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

# 实验账本

第 02 段验收。原 失败日志 (local archive)显示 V01 误差 0.0412，缩小步长仍不收敛。独立参考将单个车角的弹簧、阻尼、轮胎和非簧载质量放大四倍。仅修正 [参考方程](validation/order.py) 的聚合系数，不改变车辆代码及 10⁻⁵ 门槛。重新运行 (local archive) 的 23 组均通过，[逐项结果](docs/stages/02-order.md) 的最大终点误差 2.765×10⁻⁷ 以下。12 组可估计的末阶约 3.935–4.191，其他 11 组已进入本试验精度下限。每个模型取一个合成内点，不能推断全域或实车精度。

修正空间求解后的回归 (local archive) 为 55 项通过，无底层异常。加入单角尺度和一致垂向耗散检查后 57 项通过 (local archive)。第 03 段接触原语加入后 61 项通过 (local archive)。独立参照、回归和界面测试是分开的验收项。

02.5　[脚本](validation/stage02.py) 已算出 5、15、25 m/s 定速线性稳态半径 143.35、170.13、223.71 m，转角 0.02 rad。单轨与双轨镜像 S 形开环转向均通过，10 ms 对 5 ms 步长的横向位移最大差均小于 2.47×10⁻⁸ m。对称车身的同相模态与解析结果一致，频率约为 1.2202、11.5942 Hz。[原始记录](reports/stage02.json)。空间车身功率、姿态约束和静力平衡共两项测试通过，见 记录 (local archive)。以上均为合成条件。

v0.1 本机 43 项通过，去除可选 VDSim 后 42 通过、1 跳过。[数值记录](reports/evidence.json) · [补充对照](reports/extra_checks.json) · [步长反例](reports/step_study.json)。只证明记录中的工况。

01 运行 python -m validation.cards 生成 68 张卡，其中 23 张具有逐变量单位。python -m validation.migrate 通过，23 项旧包布局及抽查的五步轨迹与离散雅可比一致，参考点往返、梯度和树结构断言通过。详见 [原始输出](reports/migration.json)。

2026-12-27 第 01 段回归 43 项通过，耗时 172.51 秒。第 02 段 G04 专项 2 项通过，耗时 75.07 秒。两次 pytest 退出码均为 0。回归日志 (local archive) · 预测日志 (local archive)

首次自动续做复核。node viewer/check02.cjs 通过 1280、390、320 三种宽度及首末帧交互。node validation/check_stage02.cjs 逐帧核对单轨和双轨原始数组及图示差值，201 帧的最大横向分歧约 0.15221 mm。三档稳态力与力矩平衡通过。独立代入无阻尼特征行列式，最大归一化残差 3.64×10⁻¹⁴。仅对应当前合成工况。原空间测试日志含底层异常，撤回干净通过判定，等待新版本复测。

13:30 自动复核。旧版 54 项回归有访问冲突，修订后空间专项 3 项无异常，迁移 23 项一致。python -m validation.brush_reference 的 100 点联合刷子力中点积分与闭式差不超过 0.000191 N。python -m validation.order 独立标量方程与 DOP853 对照 23 组 RK4。全量测试使用 OMP_NUM_THREADS=1、MKL_NUM_THREADS=1、PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 和 python -m pytest -q -p no:cacheprovider。

03 完整验收。python -m pytest -q -p no:cacheprovider 共 67 项通过，无访问冲突。原始日志 (local archive) · [联合试验与适用范围](docs/stages/03-system.md) · 页面测试 (local archive)。

v0.3.0 临时解压目录校验文档链接、用 wheel 独立运行文档示例、回归 66 通过 1 个可选依赖跳过。开发分支 python -m validation.fleet 通过。第 04 段四项专项和整套 71 项均通过。

04 验收。python -m validation.special 复算 81 帧车身矩形与静力，python viewer/stage04.py 和 node viewer/check04.cjs 完成 3 个宽度、5 个构型、首末帧和空满载占比检查。页面数据与 special04.json 全量一致。整套 80 项通过，退出码 0。见 [构型说明](docs/stages/04-special.md)、测试 (local archive) 与 界面记录 (local archive)。

05 合成验收 88 项回归全部通过。四轮 RK4 九次采样、分区制动镜像、重力与压力缩放、卸载、复驶及快照回滚通过。页面数据与实验 JSON 一致，3 宽度 × 7 层及回滚画面核验通过。见 [方法与结果](docs/stages/05.md) 和 [应用边界](docs/stages/05-coverage.md)。

## 06.1–06.2 外部基线

[复现与误差预算](docs/stages/06.md) · [同动作比较](reports/fidelity06.json) · [原生函数](reports/lf_native.json) · [轮端力回放](reports/lf_replay.json) · 页面检查 (local archive) · 90 项回归 (local archive)。CommonRoad ST 与 D01 在 9 个工况下横摆角速度最大差约 5.55e-17 rad/s。LFDM 300 个同力输入点的导数分量最大绝对差约 3.56e-15。两者只检验相应方程和映射，不能据此推断真实车辆偏差。

2026-12-27 15:30 自动续做 06.3。[Chrono 刚性与 SCM](docs/stages/06-chrono.md) 7 组起步、2 次落座，动态冲量通过，静载残差 0.338% 超过 0.1%。回归 92 项通过 (local archive)，不含静载验收。

2026-12-27 16:00 自动续做完成 [06.4 六项选型与本地探测](docs/stages/06-interfaces.md)及 [06.5 同动作轨迹与耗时](docs/stages/06-matched.md)。六项可选引擎或接口未联机。三条 ST 与 D01 等价轨迹各 200 步，六列最大绝对差低于 10⁻⁹。98 项回归 (local archive)通过，06.6 静载未验收。

2026-12-27 16:30 自动完成 [06.6 接触与土槽](docs/stages/06-gate.md)。12 项台架、2 次整车静载、3 档 SCM 网格。限定地块质量的平均支承力偏差 0.00834% 和 0.00842%。101 项回归 (local archive)通过。Edge 沙箱启动超时，停止阻塞进程后在本机无头重测，3 种宽度、9 工况、2 模式和 3 新面板通过 (local archive)。开始 07.1。

2026-12-27 按用户要求取消定时任务，连续完成 07–12。本地 v1.0.0 研究交付。7 份实车记录、D01 两次独立留出、四后端求导、14 组闭环、3 个热分支、离线回放、Notebook、111 项工作区测试、持续 10000 步与独立 wheel 导入。[逐段证据](PROGRESS.md) · [复现与边界](docs/stages/12.md)。

1.1: 139 tests (local archive), installed wheel (local archive), offline UI (local archive), [16 simulations](reports/field_runs.json) and [measured replay](reports/measured.json). The comparisons include failures and are not a certification.
