# 04　现有工具能复用什么

[总览](../README.md) · [证据索引](05-sources.md) · [架构](02-architecture.md)

**实包复核更新**　VDSim 网页展示 Torch 后端。本次取得的 0.1.2 wheel 中没有 vdsim/backends 目录，只复现了 NumPy 接口。以下是网页能力对照，实际接入状态以[逐项审查](07-decisions.md)和[第三方记录](../third_party/README.md)为准。

## 1　先判断是否值得再开发

**单做可微单轨和四轮仿真，优先试用已有实现。** VDSim 已公开展示 NumPy、PyTorch、2/7/10 DOF、批量计算、Euler/RK4、标定和降阶示例 [R33](https://pypi.org/project/vehicle-dynamics-sim/) [R84](https://github.com/fabien-lionti/vdsim)。LFDM 已覆盖多种降阶车辆、CPU/CUDA 和部分灵敏度接口 [R34](https://github.com/uwsbel/low-fidelity-dynamic-models) [R35](https://joss.theoj.org/papers/10.21105/joss.06548)。以“支持多自由度、GPU 和可微”为唯一目标，很容易重复开发。

建议把首个可交付成果定义为**同一辆车、同一试验、多个模型与可追溯的差异解释**。具体价值在于能回答几个联动问题。旧模型没这个状态时如何初始化，哪些输入能无损地转换，哪类动作超出了模型边界，哪些梯度已经验证，策略换用另一物理模型后还剩多少效果。以下是针对本项目的取舍，未对所有仓库逐行审计，也没有做横向跑分。

## 2　软件与研究项目对照

|项目|已有能力或侧重|建议的复用方式|先核对的边界|
|---|---|---|---|
|CommonRoad Vehicle Models / Drivability Checker [R31](https://pypi.org/project/commonroad-vehicle-models/) [R32](https://commonroad.in.tum.de/docs/commonroad-drivability-checker/sphinx/_modules/commonroad_dc/feasibility/vehicle_dynamics.html)|从质点、运动学、单轨到多体，状态和输入转换、参数及可行性检查|先做轨迹导入和 K03 对照，再比较单轨|位置参考点、状态顺序、输入约束、低速分支，核对具体发行包|
|VDSim [R33](https://pypi.org/project/vehicle-dynamics-sim/) [R84](https://github.com/fabien-lionti/vdsim)|最直接的可微车辆动力学对照，含线性及简化魔术公式轮胎|先试验 D01、W02 能否以轻量适配接入，借鉴标定示例|同名 DOF 的实际状态、力矩接口、轮荷和低速处理，固定许可与提交后再决定代码复用|
|UW–Madison LFDM [R34](https://github.com/uwsbel/low-fidelity-dynamic-models) [R35](https://joss.theoj.org/papers/10.21105/joss.06548)|11/18/24 DOF，CPU、CUDA、半隐式或隐式路线|离线生成对照轨迹和吞吐基准|CPU 部分参数的前向灵敏度及右端雅可比，不自动等同于 GPU 全轨迹反传|
|TUM Open Car Dynamics [R36](https://github.com/TUMFTM/Open-Car-Dynamics)|C++ 组合式车身、传动、转向，另接轮胎和气动|参考部件接口，对照赛车与延迟工况|仓库明确提示真实赛车参数受限，默认配置不能充当验证过的 AV-21|
|Project Chrono [R23](https://api.projectchrono.org/wheeled_tire.html) [R28](https://api.projectchrono.org/vehicle_terrain.html) [R29](https://api.projectchrono.org/vehicle_models.html)|多体、各类悬架、客车/卡车/履带、轮胎和地形|复杂工况离线参照，先通过文件交换，再评估联合仿真|轮胎与地形兼容，接触时步和约束，参数证据另审|
|OpenVD Lateral [R37](https://github.com/andresmendes/Vehicle-Dynamics-Lateral)|刚性与铰接车辆横向仿真|复核符号、铰角和稳态横摆趋势|统一坐标、模型假设和平台依赖|
|Nonplanar Vehicle Control [R08](https://arxiv.org/abs/2204.09720) [R38](https://github.com/thomasfork/Nonplanar-Vehicle-Control)|非平面道路、车辆建模与控制|构建横坡和坡顶基准，比较平路近似|路面导数、参数域和接触条件|
|Fastest-lap [R47](https://github.com/juanmanzanero/fastest-lap)|瞬态赛车模型与圈速优化|评估最优控制、导数和约束接口|策略比较必须统一赛道、气动、轮胎与目标|
|Modelica VehicleInterfaces [R48](https://github.com/modelica/VehicleInterfaces)|汽车子系统接口和装配|参考端口、力和功率传递，准备 FMI 适配|连接器因果关系与约束求解|
|FASTSim [R30](https://www.nlr.gov/transportation/fastsim)|动力总成、性能和能耗分析|纵向能源子系统的独立对照|查看驾驶循环的输入因果性及轮端边界|
|F1TENTH Gym JAX [R39](https://f1tenth-gym-jax.readthedocs.io/en/latest/dynamics.html)|运动学、动力学、低速切换和平滑混合|作为缩比车与切换压力测试的参照|文档中的阈值是该配置的选择，不能移植为通用物理常数|
|TorchDriveSim [R40](https://github.com/inverted-ai/torchdrivesim)|PyTorch 二维可微运动学与观测|测试从动作到观测的训练链|分开检查车辆动力学、视觉可微与离散事件的梯度|
|Waymax [R41](https://github.com/waymo-research/waymax) [R42](https://waymo-research.github.io/waymax/docs/autoapi/waymax/dynamics/bicycle_model/index.html)|JAX 多智能体、日志及动作反演|作为场景格式和策略对照，隔离依赖|曲率动作、尺度、状态语义以及非商业使用条款|
|GPUDrive [R43](https://arxiv.org/abs/2408.01584)|大规模多智能体仿真与 RL|研究异构车队分组和环境吞吐|场景步与单车动力学子步分开计时|
|Autoware 简易仿真 [R46](https://autowarefoundation.github.io/autoware.universe_planning/pr-5661/simulator/simple_planning_simulator/)|目标转角、速度或加速度和一阶时延|复核控制指令到实际轮角的链路|指定文档版本、坐标、控制周期和反馈时延|
|CARLA / TAD Sim [R44](https://carla.readthedocs.io/en/latest/tuto_G_chrono/) [R45](https://github.com/Tencent/TAD_Sim)|完整场景、交通与感知闭环|后续桥接，保留独立无渲染运行能力|自车状态唯一写入者、碰撞归属、仿真时钟与物理回退|
|Deep Dynamics [R49](https://arxiv.org/abs/2312.04374) [R50](https://github.com/linklab-uva/deep-dynamics)|通过历史状态和控制估计受物理范围约束的系数|建立 N01 的可比较基线|有界不代表可辨识，代码和训练资料许可另核|
|DiffStack / Analytic World Models [R56](https://github.com/NVlabs/diffstack) [R57](https://arxiv.org/abs/2502.10012)|模块之间的反传及与可微动力学相连的状态预测|验证端到端梯度和反问题接口|分开报告状态预测、决策质量和可微路径边界|

商用或受限工具可作为拥有相应授权的用户的外部对照。Vehicle Dynamics Blockset 的模板适合核查自由度命名 [R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html)，MF-Tyre/MF-Swift 文档适合核对轮胎能力差异 [R27](https://2023.help.altair.com/2023.1/hwdesktop/hwx/topics/motionview/MFTyre-MFSwift_Help.pdf#page=24)。对 CarSim、TruckSim、CarMaker 等，只预留记录导入或经用户确认的联合仿真接口，不能预设所有产品和版本都能导出同样的状态、导数和参数。

## 3　先做三个接入试验

|试验|保持相同|应当看到|不一致时的排查顺序|
|---|---|---|---|
|CommonRoad 运动学 ↔ K03|后轴位置、轴距、符号、初始轮角、上下限内的加速度及角速率|直行与定圆解一致，积分误差随步长减小|参考点、速度基准、弧度、约束生效位置、积分方法|
|VDSim ↔ 首版内核|先选可匹配的最小子系统，同一输入和参数，在平路小扰动工作区比较|轮胎小滑移斜率、合力矩、状态导数及离散梯度能逐级解释|整轴/单轮、轮胎角正号、加速度语义、载荷与转向映射、时步|
|LFDM 或 Chrono ↔ W02|同车几何和质量、对称静态轮荷、同一轮端动作。先平路后加一个效应|共同观测量有一致的初始响应趋势，新增效应差异有记录|执行器、接地点、滚动半径、轮荷转移、轮胎瞬态、悬架和接触求解|

若现有实现完整满足状态语义、许可、批处理、诊断和梯度要求，优先编写适配器或向上游贡献。只有可重复的缺口才触发新写内核。物理假设不同的实现只比较共同观测量和趋势，不强求逐步数值相等。

### 场景与数据接入

先把 OpenDRIVE / OpenCRG 的道路几何与路面细节接到统一查询接口，再把三角网、分层介质和有历史的地形作为独立后端。拟用 Chrono 做硬路与软地对照，逐项验证接触兼容性 [R23](https://api.projectchrono.org/wheeled_tire.html) [R28](https://api.projectchrono.org/vehicle_terrain.html)。AutoMine、Boreas、TartanDrive 和 Barefoot Rover 可分别辅助矿区感知、季节定位、越野运动和轮面接触研究 [R108](https://automine.cc/) [R109](https://arxiv.org/abs/2203.10168) [R110](https://theairlab.org/tartandrive-dataset/) [R111](https://zenodo.org/records/5033623)。不得把这些数据全部视为带轮胎力真值的动力学日志。见[场景适用范围](06-environments.md)。

## 4　开源方案与数据治理

原创代码采用 [MIT](../LICENSE)。第三方软件、试验数据、模型权重、标定参数和示例车辆分别建立来源记录，至少包含来源链接、版本或提交、原始条款、可否修改与分发、引用要求和复核时间。下表只摘录公开页面线索，发布前以具体版本和文件为准。

|公开页面标注|项目例子|建议动作|
|---|---|---|
|BSD、MIT 或 Apache-2.0|CommonRoad 模型包 [R31](https://pypi.org/project/commonroad-vehicle-models/)、LFDM [R34](https://github.com/uwsbel/low-fidelity-dynamic-models)、Open Car Dynamics [R36](https://github.com/TUMFTM/Open-Car-Dynamics)、TorchDriveSim [R40](https://github.com/inverted-ai/torchdrivesim)|核实具体许可文本、文件头、第三方子模块及署名义务|
|GPL-3.0|Deep Dynamics [R50](https://github.com/linklab-uva/deep-dynamics)|先做独立实验对照，复制或分发前审查兼容性|
|非商业使用协议|Waymax [R41](https://github.com/waymo-research/waymax)|不放入默认依赖，单独审查代码与数据集适用范围|
|本调研尚未确认完整授权链|VDSim、车辆参数、轮胎台架和第三方数据|保留方法说明和加载器，确认允许范围后再分发|

将数据清单区分 synthetic、manufacturer、measured、identified 和 derived。每个拟合参数追溯到原始记录、单位、测量误差、拟合代码、训练工况和不确定度。合成演示车使用中性名称，禁止让未经核验的默认参数冒充某一真实车型。训练与评估脚本记录输入文件哈希。公开复现包仅包含可分发的材料。
