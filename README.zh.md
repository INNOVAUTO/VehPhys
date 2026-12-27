![VehPhys](viewer/vehphys.svg)

# VehPhys: A Vehicle Dynamics Library for Physics-Based Design and Simulation

**Version 1.3.0**

打开 [首页](index.html) 或 [车辆回放](lab.html)。[模型清单](docs/model_scope.csv) · [英文指南](README.en.md) · [验证范围](docs/toolkit.md)

## 历史版本说明

本地研究版 v1.0.0。先打开[离线车辆回放](lab.html)，或查看[验收与限制](docs/stages/12.md)和[英文教程](README.en.md)。23 组可推进方程与研究目录分层登记。实车证据仅覆盖 D01 在指定速度和转向范围内的条件横摆率回放。未完成实车控制或安全认证。

[分段进度](PROGRESS.md) · [23 组独立误差](docs/stages/02-order.md) · [轨迹与相平面](stage02.html) · [轮荷与摩擦利用率](stage03.html) · [联合模型调用](docs/stages/03-system.md)

原始设计与 explorer.html 记录 v0.1 基线。v0.3 另提供曲面坐标、显式倒车、空间车身、轮地瞬态、悬架与驱制动耦合试验。直接用浏览器打开 explorer.html，无需启动服务。可以在 12 组转向工况中读取四个基线的曲线，检索 68 项模型和方法，查看 31 项场景对能力的要求。曲线来自本次本地运算结果。查看原始参考链接时才需要网络。

历史核心安装包仅含原创 Python 模块。完整项目请保留本目录结构，以便使用数据、验证脚本和上游对照。

## 从项目根目录运行

Python ≥3.10，核心依赖 PyTorch 2.1 或以上。使用已装 Torch 的环境可以在根目录直接导入。完整验证另需 numpy、scipy、matplotlib、pyyaml、pandas、gymnasium 和 pytest。下面的可选安装命令只面向准备好的项目环境。GPU 依赖按设备选择。本机实际使用 Python 3.10.19。

```powershell
python -m pip install -e ".[validation]"
```

```python
import torch
from vehphys import LAYOUT, Params, step, rollout, linearize

x = torch.tensor([0., 0., 0., 15., 0., 0.], dtype=torch.float64)
u = x.new_tensor([.04, 0., 0.], requires_grad=True)
print(LAYOUT["D03"])
out = rollout("D03", x, u.repeat(50, 1), Params(), mu=.9, dt=.02, substeps=2)
assert out.valid.all()
print(out.x[-1], torch.autograd.grad(out.x[-1, 5], u)[0])
A, B = linearize("D03", x, u.detach(), dt=.02, substeps=2, mu=.9)
print(A.shape, B.shape)
```

### 实际 API

- LAYOUT 给出状态和输入顺序。支持单样本 [nx]、[nu] 以及相同批维的 [...,nx]、[...,nu]。同批同一模型。状态和输入的精度及设备必须一致。支持 float32 和 float64，验证以 float64 为准。参数为共享标量或零维张量，未提供每车独立参数批。
- rhs 返回 dx、valid、aux。step 与 rollout 返回 x、valid、saturated。rollout 的第一个输入维度是时间 T，状态保留 T+1 帧，两个布尔量为 T 个区间。无效状态拒绝推进，需由上层诊断并处理。linearize 返回单个有效样本的 A、B，需主动避开切换边界。
- 输入单位按 SI。K03 的 [aR,delta_rate]、D01 的 [delta,U]、D03 的 [delta,fx_front,fx_rear] 与 W02 的四轮转角加四轮净扭矩不可互换。W02 顺序 FL、FR、RL、RR。mu 传标量、末维 1、轴级末维 2 或轮级末维 4，随模型选择。逐步给定使用 mu_history。单轨禁止传四轮附着。不要将按车的 [B] 误传为接触维，应给 [B,1]。
- 轮胎选项为 linear、magic 或 fiala，用于 D03、D04、D05、W01、W02 的纯侧向请求。其他模型不读取此选项，只有含附着力计算的模型使用 mu。D01 可加载限定范围的有效转向标定。默认演示参数不对应实车。
- 当前可执行 API 与[目标架构](docs/02-architecture.md)区分。无通用多体求解器和训练框架依赖。外部参考适配器仅在项目源码目录的验证流程中使用，不随核心 wheel 安装。

### 复现实验和测试

```powershell
python examples/selection_check.py
python examples/scenario_check.py
python examples/scenario_check.py W02 X01
python -m pytest -q
python -m validation.external
python -m validation.extra_checks
python -m validation.step_study
python -m validation.verify
python -m validation.order
python -m validation.brush_reference
python -m validation.stage02
python -m validation.stage03
python viewer/stage02.py
python viewer/stage03.py
python viewer/build.py
```

前两个脚本只需标准库。validation.verify 重新生成 evidence.json，根据 GPU 及可选参考包的实际可用性登记结果。step_study 专门绕开整步的保护检查，调用连续右端复现步长反例。原始结果建议复算前另存。浏览器回归可选用 Node.js、Playwright 和 Edge 运行 node viewer/check.cjs。

在已构建 wheel 的项目目录运行 `python -m validation.bundle` 可校验上游文件、核对核心代码与安装包的一致性，并重新生成项目 ZIP 和 SHA-256 校验文件。打包前请检查新增文件的公开范围。

## 资料导航

|资料|重点|
|---|---|
|[完整方案](DESIGN.md) · [实测数值记录](reports/evidence.json) · [补充对照](reports/extra_checks.json) · [步长扫描](reports/step_study.json)|结论、实验假设和反例|
|[原始模型表](docs/catalog.md) · [审查表](docs/07-decisions.md) · [状态 JSON](model_review.json)|模型族、适用边界、当前可用性|
|[方程与表征](docs/01-models.md) · [核心代码](vehphys/core.py) · [独立部件](vehphys/components.py)|几何、轮胎、载荷、特殊车辆|
|[架构](docs/02-architecture.md) · [模型卡草案](examples/d03-spec.json)|学习、强化学习、端到端、世界模型及实验工具接口|
|[环境与接触](docs/06-environments.md) · [任务目录](docs/scenarios.md) · [需求 JSON](scenarios.json)|铺装、港口、矿山、冻融、自然地形、地外|
|[验证计划](docs/03-validation.md) · [测试](tests/test_models.py)|12 组车辆与 16 组环境专项计划、实际回归|
|[项目对照](docs/04-ecosystem.md) · [第三方归档](third_party/README.md) · [来源索引](docs/05-sources.md)|127 条资料、版本、许可和再分发界限|

原创代码与配套文档采用 [MIT](LICENSE)。第三方材料适用各自条款。当前未对外发布。
