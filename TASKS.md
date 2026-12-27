# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

# 可追溯任务清单

## 01 统一内核

- [x] 01.1 登记68项来源与成熟度
- [x] 01.2 为23组状态生成单位及参考点卡
- [x] 01.3 分离模型注册、求解器和方程
- [x] 01.4 实现参考点变换与车辆拓扑校验
- [x] 01.5 复核迁移前后轨迹、雅可比与原包
- [x] 01.6 提交推导与复现实验文档，完成模型证据矩阵并复核本段门槛

## 02 车辆模型

- [x] 02.1 整理CV到CTRA及单双轨方程，见 [预测](docs/stages/02.md) 与 [操稳](docs/stages/02-dynamics.md)
- [x] 02.2 实现位置、航向、曲面与速度表征转换
- [x] 02.3 完善定速、非线性、轮速和倒车模型
- [x] 02.4 推导空间车身和11至24自由度代表构型（原生联合运行在 06）
- [x] 02.5 对照稳态圆周、变道和悬架模态，见 [回放](stage02.html) 和 [数据](reports/stage02.json)
- [x] 02.6 提交推导与复现实验文档，完成轨迹与相平面对照并复核本段门槛。见 [逐模型误差](docs/stages/02-order.md)

## 03 轮胎与执行器

- [x] 03.1 复核Brush、Fiala、Dugoff、MF和TMeasy。见 [适用范围](docs/stages/03-tires.md)
- [x] 03.2 实现联合滑移、松弛及低速分支。见 [接触验证](tests/test_contact.py)
- [x] 03.3 耦合动态轮荷、离地和悬架
- [x] 03.4 实现转向、驱制动、热衰退及能耗
- [x] 03.5 校验摩擦边界、能量账和时延
- [x] 03.6 提交推导与复现实验文档，完成轮胎力与轮荷曲线并复核本段门槛

## 04 多车型

- [x] 04.1 建立轴组、轮毂、关节和载荷配置
- [x] 04.2 实现乘用、商用与多挂模型
- [x] 04.3 建立港口多轴及矿卡案例
- [x] 04.4 实现两轮、履带、农机、极地及摇臂车拓扑
- [x] 04.5 测试变载、转向和关节约束
- [x] 04.6 提交推导与复现实验文档，完成构型与扫掠轨迹并复核本段门槛

## 05 道路与介质

- [x] 05.1 为31场景登记39类需求
- [x] 05.2 实现坡面、湿滑、分区及各级接地采样
- [x] 05.3 实现土壤压沉、剪切、卸载和复驶
- [x] 05.4 实现冰雪、冻融与不同重力配置
- [x] 05.5 评估SCM、DEM、SPH、MPM和降阶接口
- [x] 05.6 提交推导与复现实验文档，完成轮迹与沉陷地图并复核本段门槛

## 06 跨保真验证

- [x] 06.1 明确L0至L5适用输出和误差预算
- [x] 06.2 接入CommonRoad与LFDM基线
- [x] 06.3 接入Chrono多体与地面基线，见[联算与限制](docs/stages/06-chrono.md)。静载与土槽门槛留在 06.6
- [x] 06.4 评估FASTSim、CARLA、SUMO、MuJoCo、FMI及ROS2
- [x] 06.5 比较同参数同动作轨迹并报告开销
- [x] 06.6 提交推导与复现实验文档，完成多保真误差带并复核本段门槛。见[验收与限制](docs/stages/06-gate.md)

## 07 数据与辨识

- [x] 07.1 筛选实测数据并记录许可与摘要
- [x] 07.2 对齐时间、参考点和输入信号
- [x] 07.3 建立参数库、可辨识性与置信区间
- [x] 07.4 分试次标定和独立留出
- [x] 07.5 执行制动、操稳、路谱、坡道及软地验证
- [x] 07.6 提交推导与复现实验文档，完成实测残差分箱并复核本段门槛

## 08 求导与性能

- [x] 08.1 推导平滑域和事件梯度约定
- [x] 08.2 验证Torch批量、GPU及长时反传
- [x] 08.3 建立NumPy、JAX与CasADi对照
- [x] 08.4 按瓶颈评估C++及CUDA优化
- [x] 08.5 比较物理、平滑和代理模式
- [x] 08.6 提交推导与复现实验文档，完成误差与吞吐量图并复核本段门槛

## 09 驾驶算法

- [x] 09.1 建立物理损失、PINN和残差基线
- [x] 09.2 实现Gymnasium及多车批处理
- [x] 09.3 实现模仿、强化和模型学习示例
- [x] 09.4 实现端到端轨迹头与闭环反馈
- [x] 09.5 对照MPC、MPPI、iLQR及策略迁移
- [x] 09.6 提交推导与复现实验文档，完成奖励与越界回放并复核本段门槛

## 10 世界模型与智能体

- [x] 10.1 定义物理自车写入权与环境状态
- [x] 10.2 实现动作条件预测和反事实分支
- [x] 10.3 验证复驶、随机源与未来信息隔离
- [x] 10.4 提供受限的选型、仿真及报告工具
- [x] 10.5 完成矿卡下坡热衰退案例
- [x] 10.6 提交推导与复现实验文档，完成反事实轨迹树并复核本段门槛

## 11 交互平台

- [x] 11.1 整合模型、参数和状态浏览器
- [x] 11.2 二维车身、轮胎力及悬架动画
- [x] 11.3 三维地形与车辆运动回放
- [x] 11.4 集成梯度、相图、实验对照及导出
- [x] 11.5 验证Notebook、桌面与移动端
- [x] 11.6 提交推导与复现实验文档，完成联动时间轴并复核本段门槛

## 12 工程与发布

- [x] 12.1 固定接口、版本和兼容策略
- [x] 12.2 建立CI、长时测试与安装矩阵
- [x] 12.3 完成中英文文档、教程、贡献及引用
- [x] 12.4 审核数据、软件许可及已知缺陷
- [x] 12.5 构建源码、wheel、校验和及干净环境复测
- [x] 12.6 提交推导与复现实验文档，完成发布验收看板并复核本段门槛
