# 02　开源工具架构决策稿

[总览](../README.md) · [物理约定](01-models.md) · [验证与开发顺序](03-validation.md) · [D03 模型卡草案](../examples/d03-spec.json)

## 1　产品边界与首要用户

建议定位为**物理驱动的车辆动力学模型库、可微计算内核和跨模型测试工具**。首要用户是用 Python 训练策略、做系统辨识、验证规划控制的研究者。车辆级输入输出必须足以解释策略为什么失败。道路和地形可外部导入。场景规格、接触查询、动态地表快照及能力核对属于内核接口，详见[环境设计](06-environments.md)。首版不做传感器渲染器、完整交通仿真、实车控制栈或通用多体求解器。

一条基准工作流是从同一段有时戳的转角和速度记录出发，先给出后轴运动学预测，再用质心动力学估计横摆与轮胎力，最后在四轮模型重放可实现的轮端动作，找出第一个越界量。记录不同层级之间额外引入的控制器、未知初态和假设。若原始记录只有轨迹，评测目标改为“有给定跟踪器时的可执行性”，不能包装成实车动作回放。

## 2　软件边界

|建议模块|负责的对象和操作|禁止默认行为|
|---|---|---|
|specs / registry|版本、模型卡、参数、量纲、能力索引、许可来源|凭 DOF 数或字符串相似度选模型|
|frames / states|参考点、坐标变换、投影、升维初始化、估计器接口|静默给缺失状态补零|
|topology / components|车身、轴组、轮毂、轮胎、关节、执行器、气动、接触候选|假设所有车都恰有四个独立轮|
|scene / terrain / contact|环境场、表面定位、逐轮或接触斑求解、地形记忆、快照与回滚|按材料名指定恒定 μ，或让每个车轮私有化同一条车辙|
|models|连续右端、离散映射、隐式残差、可观测量|模型内部读取文件、全局时钟或随机数|
|solvers / derivatives|子步、事件、线性化、JVP/VJP、收敛诊断|将任意求解器都标为可反传|
|calibration / observations|时钟对齐、噪声、传感器测点、辨识、参数后验|在策略观测中泄漏真实 μ 或测试集参数|
|rollout / envs|批量推进、任务封装、奖励、终止、复位|把奖励和碰撞判定写入轮胎函数|
|bench / adapters|实车回放、交叉对照、数据导入、第三方桥接|外部物理引擎和本库同时更新自车|
|tools|只读查询、限额仿真、结果与追踪文件|语言模型动态执行脚本或绕过越界标志|

**拓扑用来组装，数值计算使用固定布局。** 用 body、joint、axle、hub、contact 构成装配关系，编译时生成实体顺序、轮位、状态切片和依赖关系。首版用四个显式工厂和小型张量函数，暂缓做通用方程编译器。同一批次只包含同一拓扑、状态布局和求解策略，车型参数和路况可逐样本变化。异构车队按模型分组推进后按原 ID 合并。每个部件声明端口坐标、因果方向和直接馈通。发现轮荷与加速度等代数环时显式选求解方式或拒绝装配。

## 3　必须稳定的接口

当前原型已经提供函数式 rhs、step、rollout、linearize，见[可执行范围](../DESIGN.md)。以下为拟议 API，均未发布。构建期可用有名称的参数对象，计算期把连续量装为浮点张量，布尔有效性与事件记录分开存储。训练调用不得隐式转成 NumPy 或 Python 标量。

```python
spec = registry.describe("D03", revision=1)
model = build(spec, backend="torch", numeric="reference")
x0, memory, init_report = model.initialize(measurements, params, context0)
result = model.step(x0, memory, u0, params, context0, dt)
traj = model.rollout(x0, memory, U, params, contexts, dt)
A, B, P, report = model.linearize_discrete(x0, memory, u0, params, context0, dt)
y, mask = model.observe(result, sensor_spec)
```

- 单步 x 为 [B,nx]，u 为 [B,nu]，参数 [np] 或 [B,np]。多步输入 [T,B,nu]，状态 [T+1,B,nx] 含初值，区间动作、积分量、事件与有效掩码按 [T,B,…]，端点观测注明时刻。T 表示控制间隔数。静态参数共享时的反向梯度聚合须说明是总和还是均值。
- 时间用整数 tick 与秒制间隔，控制默认在 [tk,tk+1) 零阶保持。变化的路面按子步轮位查询，固定时序上下文声明插值方式。执行器、积分器、策略和传感器可多速率。记录采样时刻以及数据到达时刻，防止使用未来信息。
- 上下文分成只读配置和有状态的世界快照。静态场可保留原 step 签名，地形可变时使用 world_step(world, actions, dt) 统一推进所有车辆与介质，写回新快照。先做[场景能力检查](scenarios.md)，再核对本次参数、天体和可微边界。
- memory 含延迟队列、模式和显式随机状态等。**会影响下一步且需要求导的连续记忆并入增广状态**，例如松弛、执行器、神经隐态和延迟队列中的连续值。导数报告注明哪些记忆固定，离散索引不当作连续量。复位一次性清除历史。
- result 返回 next_state、next_memory、实际生效输入、可观测量、逐样本有效性、事件位、求解诊断。批次里单个失败样本冻结在末个有效状态，单独记录失败并屏蔽后续损失，同时单报失败率，防止算法靠失败逃避惩罚。
- 能力按模型声明。显式 ODE 有 rhs(t,x,u,p,c)，原生离散模型有 transition，隐式模型有 residual(t,x,xdot,z,u,p,c)。统一包装 step 和 rollout。外部有状态引擎可仅支持 reset/advance/observe，不伪造 rhs、批处理或梯度。
- 上述模型卡展示 D03 的一种配置。数值保护速度、子步和参数只作例子，calibrated_domain=null 代表未标定。加载时检查正质量与惯量、实体引用、角度单位、时间步与参数范围。语义变化升级模型版本，参数和求解器另有签名。

## 4　状态与动作适配是独立产品能力

### 状态转换

|转换|性质|规则与最小返回值|
|---|---|---|
|同一刚体上后轴 ↔ 质心位置及速度|给定位姿、角速度和几何时精确|包含 ω×偏置。只改位置而不改速度必须报错|
|vx,vy ↔ V,β|非零速度且固定分支时局部可逆|保留方向和分支，零速置方向不可观测标记|
|世界 ↔ Frenet|投影域内局部可逆|保留参考线 ID、段号、投影残差，不在岔路自动跳段|
|K03 → D03|带假设的升维|用无后轴侧滑约束给出 vy=b r、r=vR tanδ/L，仅为运动学初猜。必要时先拟合稳定转弯或短时热启动|
|D03 → K03|通常有损|计算后轴侧速 vy−b r，超容差则拒绝无滑解释。保留真实转角和由曲率反算的等效角两个字段|
|D03 → W02|轮速未确定|初始化 ωi=ui/Re 是纯滚动先验，若已有驱动力需反解滑移或依据实测轮速，标注多解和不确定性|
|W02 → D03|有损投影|保留合力和合力矩差额。左右差动产生的额外横摆力矩在标准 D03 中可能无对应输入|
|传感器 → 物理状态|估计问题|返回均值、协方差、有效掩码、使用的历史区间与参考点。可选 EKF、UKF、MHE 或学习估计器 [R55](https://re.public.polimi.it/bitstream/11311/1266470/1/J_2024_IEEEAccess_A_Literature_Survey_on_Sideslip_Angle_Estimation_Using_Vehicle_Dynamics_Based_Methods.pdf#page=7)|

转换结果统一包含 exact、local、projected、estimated、unavailable 之一，另附假设、残差、丢失字段、有效域和局部雅可比能力。精确变换测往返，投影测保留量和残差，升维测先验敏感性。主流程优先整段并行对照。若在线切换，必须有有效域重叠、滞回、隐态预热、切换事件和跳变量监测。无可信映射就停在原模型的有效范围。

### 三类互相独立的比较

1. **同物理输入。** 只有语义相同才直接共享信号。例如 D01、D03 可在小扰动、近定速、同转角、同整轴刚度下比较横摆。D01 不接受真实驱动力，必须报告速度处理。
2. **同上层任务。** 给相同路径和速度目标，固定同一跟踪器与明确的执行适配器。转角指令经实际角响应，期望加速度经阻力补偿、轴间和轮间分配、驱动器变换。报告跟踪误差、分配残差和饱和率，结果包含控制器影响。
3. **同轨迹反演。** 从轨迹估计动作并回放。K03 在 vR 非零时可由 r/vR 求曲率，倒车保留符号。D03 的轴力分配、W02 的轮矩常不唯一，返回有界优化的可行性、先验和残差。禁止把反演动作直接标成驾驶员真值。归一化曲率动作可参照 [R42](https://waymo-research.github.io/waymax/docs/autoapi/waymax/dynamics/bicycle_model/index.html)。

每种方法绑定独立 experiment_id。单元测试包含角度与弧度、方向盘角与轮角、每轴和每轮刚度、IMU 比力与车体加速度、轮端净扭矩与制动幅值、km/h 与 m/s 的混用反例。

## 5　可微性按计算路径声明

### 三种运行配置

|配置|前向行为|何时可用梯度|
|---|---|---|
|reference|物理约束和硬边界，保留事件与失效|有效域内且导数通过验证的区段，边界给单侧结果或 unavailable|
|train_smooth|有版本的平滑限幅、正则化滑移或平滑过渡|仅代表该平滑模型，报告平滑宽度和相对 reference 的轨迹、约束与策略偏差|
|external|外部 FMU、多体仿真或记录|先只对照输出。仅在能力声明并通过数值检查后暴露特定导数|

“物理基准”同样是近似，不能取代实测。默认不用直通估计器伪装硬限幅梯度。若做代理反向实验，明确列出前向与反向各自的模型 ID。研究显示接触处仿真可反传仍可能给出错误梯度 [R60](https://arxiv.org/abs/2207.05060)。每个模型发布针对 x、u、θ、道路参数以及单步和多步的能力表，分别标明未实现、未验证、域内验证、分段、近似和不可用。

### 梯度与数值策略

- 目标为实际离散计算图 x⁺=Fh(x,u,θ,c)。A=∂Fh/∂x、B=∂Fh/∂u、P=∂Fh/∂θ。连续雅可比另列，不能直接给离散 MPC 使用。对 RK 中间级、轮胎计算、执行器、必要的坐标变换和子步全部求导。小系统可返回显式矩阵，批量长序列优先 JVP、VJP 和检查点重算。截断反传须标明窗口和截断偏差。
- 初期提供固定步 RK4 与简单欧拉对照。线性定速可独立用精确离散化检验。刚性轮速、松弛、悬架或接触考虑半隐式、后向 Euler 或专用 DAE 求解。每种模型单独做步长扫描。控制周期不等于积分步长。低速可比较专用离散式 [R04](https://arxiv.org/abs/2011.09612) 和带事件的切换 [R39](https://f1tenth-gym-jax.readthedocs.io/en/latest/dynamics.html)。先使所有候选分支的分母有定义再做掩码，防止梯度污染 [R64](https://docs.pytorch.org/docs/stable/notes/autograd.html)。
- 对收敛的隐式一步残差 H(y,w)=0，y 包括下一步状态和代数量，w 包括当前状态、输入与参数。若 Hᵧ 非奇异，则 dy/dw=−Hᵧ⁻¹H𝓌。实现时用线性求解，反向解 Hᵧᵀλ=∂ℓ/∂y，再返回 −H𝓌ᵀλ 及损失的直接偏导。记录残差、条件数估计、迭代次数和线性解状态。未收敛或秩亏时不承诺隐式梯度。固定迭代次数反传是另一种语义。[R67](https://web.casadi.org/docs/index.html) [R68](https://sundials.readthedocs.io/en/latest/idas/Mathematics_link.html)
- 变挡、抱死、碰撞和接触切换需定位事件、重置与时间灵敏度。仅在横截事件且前后模式确定时研究盐跃矩阵。擦边、同时事件和事件序列变化单列，无法定义可靠导数时报告不可用。固定步离散开关的分段导数不同于连续事件导数。[R61](https://arxiv.org/abs/2306.06862)
- 训练时检查状态和损失相对单位尺度的条件数，有限差分要扫描扰动尺度。参数用正值或有界变换，同时暴露物理参数和原始网络参数的梯度区别。平滑强度通过独立工况选取，按转角、速度、路面μ和轮胎工作区分箱统计模型差距。

### 技术栈选择

首版建议 Python + PyTorch，纯张量函数，CPU float64 作小规模参考，批量 float32 做性能候选。核心只实现一套主计算路径，独立解析解和少量高精度脚本作核验。采用 torch.func 的 vmap、jacrev、jvp 等须逐项测试变换限制 [R62](https://docs.pytorch.org/docs/stable/func.whirlwind_tour.html) [R63](https://docs.pytorch.org/docs/main/func.ux_limitations.html)。先验证 eager，后评估编译加速。字段、文件读取和异常拼装留在张量内核外。

|备选|何时采用|迁移成本或约束|
|---|---|---|
|JAX|主要合作方用 Waymax，或独立性能评测证明批量扫描有收益|静态布局和随机状态需一致，逐步做跨后端轨迹和梯度对照 [R65](https://docs.jax.dev/en/latest/101/transformations.html) [R66](https://docs.jax.dev/en/latest/_autosummary/jax.lax.scan.html)|
|CasADi / acados 适配|需要符号稀疏导数、轨迹优化或代码生成|先选 D01、D03 小子集重写，避免任意 Python 模型自动转译承诺 [R67](https://web.casadi.org/docs/index.html)|
|C++ / CUDA|剖析表明张量内核或实时调用开销成为瓶颈|要求黄金轨迹、梯度和内存对照，LFDM 可作参照 [R34](https://github.com/uwsbel/low-fidelity-dynamic-models)|
|外部 FMI 或多体|优先验证已有整车或复杂悬架|显式时间同步和状态所有权。FMI 的方向导数接口不能直接等同于整个联合仿真可微 [R76](https://fmi-standard.org/docs/3.0/)|

## 6　让五类算法实际用到物理约束

|工作流|计算和损失|关键对照及失败信号|
|---|---|---|
|深度学习与系统辨识|历史编码器输出少量有界参数或轮胎残差，经过物理积分层，以测量噪声加权的多步状态和力误差训练|固定物理、仅辨识、局部残差和黑箱同分割对照。检查残差耗散、参数漂移、跨车泛化|
|强化学习|无梯度批量环境用于策略采样，也可对可微策略做短时路径导数。把 μ、时延和载荷按相关先验采样|固定相同环境种子和任务，用硬约束、独立模型与域外工况重测，记录截断与真实失败 [R69](https://gymnasium.farama.org/api/env/)|
|端到端驾驶|感知或 BEV → 目标轨迹或动作 → 跟踪与执行器 → 物理状态 → 任务损失。若只有轨迹，先反演或闭环跟踪|比较几何损失、加入动力学损失、再加执行器约束。图像渲染不可微时要标出梯度停止位置 [R56](https://github.com/NVlabs/diffstack)|
|世界模型|外部环境预测道路和其他交通体。自车物理态唯一地由 step 推进。下一帧生成以动作及已算位姿为条件|相同初态和噪声分支，分别改转角、制动或 μ，检查响应方向、长时漂移、闭环观测一致性 [R57](https://arxiv.org/abs/2502.10012) [R58](https://arxiv.org/abs/2309.17080)|
|Agentic AI|检索能力、筛选工况、提出实验、执行受限仿真、归因及复测|生成可解析的实验计划。按脚本重放核验结论，保留失败和被拒工况 [R59](https://arxiv.org/abs/2405.14062)|

### 两个应优先开源的示例

**示例甲，物理驱动的参数辨识与轮胎学习。** 用 D01 初估 Cf、Cr，在 D03 复查转角延迟和轮胎工作区。决定是否引入 N01 或 N03 前，检查激励与参数灵敏度。结构化残差优先作用在轮胎力或执行器上，合力与力矩仍通过原方程传递。在被动、无储能的稳态轮胎假设下检查 Fx(ui−Reω)+Fy wi ≤ 0。瞬态胎含弹性储能时要加入能量变化再判断。保留无残差基线、正则项、域外回退和不确定性评分。参考 [R49](https://arxiv.org/abs/2312.04374) [R50](https://github.com/linklab-uva/deep-dynamics) [R51](https://arxiv.org/abs/2306.06330) [R52](https://arxiv.org/abs/1711.06586) [R53](https://arxiv.org/abs/2603.17416) [R54](https://arxiv.org/abs/2512.00289)。

**示例乙，端到端或策略的反事实复测。** 场景从相同物理状态开始。先在训练模型上选策略，再冻结策略，在 reference 和 W02 上改变单个物理量。观测由模拟测点产生，不给策略真实未来信息。若其他车只是回放，明确结果只代表固定背景。若有交互模型则随新自车状态更新，不能把录制自车视频继续当作新轨迹的观测。输出误差开始时间、首个活动约束、轮胎需求、模型间差值和相同策略下的任务结果。

### Agent 的工具契约

建议只公开 list_models、describe、validate_experiment、run_rollout、fit_parameters、compare_runs、explain_failure、export_report。输入由 JSON Schema 校验，对车型、文件、参数界、时长、样本数、计算设备和种子设置白名单及预算。模型必须标明能否处理当前路面、轮速观测和所需梯度。缺转向输入时可以提出估计实验，不能自动冒充实测。优化搜索与独立复核使用隔离场景集。

示例请求“找出左右附着不同导致横摆偏差的最小干预”。筛选能力需 left_right_contact 和 wheel_spin，因此拒绝 K03、D03，选择 W02。先用对称路面建立基线，再只改变左侧 μ，最后左右互换。若横摆增量不反号，优先检查轮序、坐标与控制器是否介入。输出 run_id、配置哈希、实际生效输入、事件轨迹、误差和可复现命令。Agent 不直接下发车辆控制指令。

## 7　开放互联的边界

静态道路和高程从 OpenDRIVE 读取，细路面可接 OpenCRG，场景动作由 OpenSCENARIO XML 转换，感知和仿真真值分开使用 OSI 适配。保留原始版本、坐标、时间基准以及不支持的字段清单。ROS 2 桥显式转换车体原点、前轮转角定义与消息时钟。[R70](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst) [R72](https://www.asam.net/standards/detail/opendrive/) [R73](https://www.asam.net/standards/detail/opencrg/) [R74](https://www.asam.net/standards/detail/openscenario-xml/) [R75](https://www.asam.net/standards/detail/osi/)

对 CARLA、TAD Sim 等环境，明确本库推进自车还是只评估外部状态。锁步运行时由单一主时钟分配子步，协商碰撞归属、重置和回退处理。以 CARLA 文档所述 Chrono 接口为例，碰撞时会切回默认物理，因此要记录引擎切换并隔离相应片段。FMI 的 Model Exchange 由宿主积分，Co-Simulation 通常由子系统自行推进，回滚和导数能力按实例验证。[R44](https://carla.readthedocs.io/en/latest/tuto_G_chrono/) [R45](https://github.com/Tencent/TAD_Sim) [R76](https://fmi-standard.org/docs/3.0/)
