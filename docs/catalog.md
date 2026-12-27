# 可检索模型目录

[返回总览](../README.md) · [物理建模说明](01-models.md) · [来源索引](05-sources.md) · [同内容 JSON](../catalog.json) · [31 项场景任务](scenarios.md)

以下为设计候选，包括整车、表征变体、部件和学习方法。排期来自初稿，实际进度见[逐项审查](07-decisions.md)。同一模型可以组合多个部件。每行给出一个常用或建议的具体配置，不推定同行文献都采用该配置。参考链接用于查阅相关理论或对照实现。

- 运动列描述物理运动、约束或求解形式。状态只列主要量，含位姿积分和隐状态，不能直接按数量推断自由度。
- 梯度列描述预期处理。光滑仅限有效域内部，分段需记录活动约束，事件涉及离散切换，隐式需对求解残差或约束求导，外部视实现另测。组合后的能力由薄弱环节决定。
- 首版指建议首先实现，扩展表示有明确后续需求，研究表示需要额外数据或方法验证，外接表示先通过适配器或离线轨迹比较。
- X/Y 为平面位置，r 为横摆率，δ 为车轮转角，ω 为轮速，φ 为侧倾角。C 表示质心，R 表示后轴中点。力、转矩和角速度的单位分别为 N、N·m、rad/s。


## 几何与运动学

|编号与方案|运动或形式|代表状态|输入与条件|适用问题及限制|梯度 / 排期|依据|
|---|---|---|---|---|---|---|
|G01 Dubins / Reeds–Shepp|路径几何|平面位置、航向与行驶方向|曲率段、弧长|泊车搜索，瞬时换向与曲率跳变需重定时|分段 / 扩展|[R06](https://www.lavalle.pl/planning/ch13.pdf#page=7) [R07](https://lavalle.pl/planning/book.pdf#page=450)|
|G02 笛卡尔质点|平移 2|X Y VX VY|世界系 ax ay|预测与碰撞筛查，缺车体姿态和轮胎|光滑 / 扩展|[R01](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325) [R32](https://commonroad.in.tum.de/docs/commonroad-drivability-checker/sphinx/_modules/commonroad_dc/feasibility/vehicle_dynamics.html)|
|G03 航向质点 / unicycle|运动学|X Y ψ v|a r|多智能体行为，静止时也能给出非零横摆|光滑 / 扩展|[R06](https://www.lavalle.pl/planning/ch13.pdf#page=7) [R40](https://github.com/inverted-ai/torchdrivesim)|
|G04 CV / CA / CTRV / CTRA|预测假设|位置、速度，按型加速度、航向与转率|常量假设或过程噪声|轨迹滤波基线，不能解释转向因果|分段 / 扩展|[R01](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325) [R06](https://www.lavalle.pl/planning/ch13.pdf#page=7)|
|G05 带附着约束质点 / g-g-v|平移或包络|s v 或平面质点|切向、法向加速度|赛道速度规划，包络依赖车速与标定|分段 / 扩展|[R05](https://www.tandfonline.com/doi/abs/10.1080/00423114.2016.1223863) [R47](https://github.com/juanmanzanero/fastest-lap)|
|K01 后轴运动学单轨|无侧滑|Xr Yr ψ vR|aR δ|泊车与倒车，允许瞬时改变转角|光滑 / 扩展|[R02](https://ieeexplore.ieee.org/document/7225830/) [R06](https://www.lavalle.pl/planning/ch13.pdf#page=7)|
|K02 质心运动学单轨|无侧滑|Xc Yc ψ Vc|aC δ|对齐质心定位，速度方向与车头有夹角|光滑 / 扩展|[R02](https://ieeexplore.ieee.org/document/7225830/) [R03](https://arxiv.org/abs/1804.08290)|
|K03 后轴带转角状态单轨|无侧滑|Xr Yr ψ vR δ|aR δ̇|首版泊车与轨迹层，仍需约束转角、附着|分段 / 首版|[R02](https://ieeexplore.ieee.org/document/7225830/) [R03](https://arxiv.org/abs/1804.08290) [R39](https://f1tenth-gym-jax.readthedocs.io/en/latest/dynamics.html)|
|K04 曲率与加加速度扩展|运动学|Xr Yr ψ vR aR κ|jR κ̇|可执行轨迹生成，曲率率上限依赖转角|分段 / 扩展|[R03](https://arxiv.org/abs/1804.08290) [R42](https://waymo-research.github.io/waymax/docs/autoapi/waymax/dynamics/bicycle_model/index.html)|
|K05 双轨 Ackermann 几何|理想纯滚动|后轴位姿、车速、转角|等效角或齿条位移|低速扫掠与轮速，转向几何误差需单独测|光滑 / 扩展|[R06](https://www.lavalle.pl/planning/ch13.pdf#page=7) [R22](https://control.ros.org/kilted/doc/ros2_controllers/steering_controllers_library/doc/userdoc.html)|
|K06 前后轴转向单轨|无侧滑|位姿、车速、前后轴角|前后角速率、纵向输入|蟹行和小转弯，不能用单一前轮角替代|分段 / 扩展|[R13](https://www.mdpi.com/2076-0825/10/8/184) [R14](https://www.inderscience.com/info/e_inarticle.php?artid=112971)|
|K07 带一阶响应和纯时延的单轨|执行器增广|基础状态、实转角、实加速度、指令队列|延迟的目标角与加速度|接口仿真，固定延迟索引对时延不可导|分段 / 扩展|[R46](https://autowarefoundation.github.io/autoware.universe_planning/pr-5661/simulator/simple_planning_simulator/)|

## 纵向、操稳与车轮

|编号与方案|运动或形式|代表状态|输入与条件|适用问题及限制|梯度 / 排期|依据|
|---|---|---|---|---|---|---|
|L01 纵向阻力模型|纵向 1|s vx|轮端合力、坡度、风|跟驰与滑行，无横向附着分配|分段 / 扩展|[R01](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325) [R30](https://www.nlr.gov/transportation/fastsim)|
|L02 单轮制动 / 牵引|纵移 1 + 轮转 1|vx ω|驱动和制动力矩、Fz|ABS 与牵引控制，静止锁止需事件|事件 / 扩展|[R23](https://api.projectchrono.org/wheeled_tire.html) [R24](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)|
|L03 动力总成与能量流|可变|车速、轴速、挡位、SOC、温度子集|踏板或需求扭矩|电耗与再生制动，倒推循环与前向因果模型分开|分段 / 扩展|[R30](https://www.nlr.gov/transportation/fastsim) [R48](https://github.com/modelica/VehicleInterfaces)|
|D01 定速线性单轨|侧移 + 横摆|vy r，vx 外给|δ|线性控制和解析基准，限正向小侧偏|光滑 / 首版|[R01](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325) [R02](https://ieeexplore.ieee.org/document/7225830/) [R37](https://github.com/andresmendes/Vehicle-Dynamics-Lateral)|
|D02 路径误差线性 / LPV 单轨|侧移 + 横摆及误差|ey eψ vy r|δ、路径曲率、调度车速|车道保持与 LQR，受线性化点与投影域限制|光滑 / 扩展|[R02](https://ieeexplore.ieee.org/document/7225830/) [R09](https://commonroad.in.tum.de/tools/commonroad-clcs/)|
|D03 非线性动力学单轨|平面 3|Xc Yc ψ vx vy r|δ Fxf Fxr|轨迹跟踪与轮胎学习，不能分辨左右轮|分段 / 首版|[R01](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325) [R02](https://ieeexplore.ieee.org/document/7225830/) [R49](https://arxiv.org/abs/2312.04374)|
|D04 速率与侧偏角单轨|平面 3 的另一表征|Xc Yc ψ V β r|δ、轮胎力或扭矩适配|漂移与可观测性分析，零速不可逆|光滑 / 扩展|[R37](https://github.com/andresmendes/Vehicle-Dynamics-Lateral) [R55](https://re.public.polimi.it/bitstream/11311/1266470/1/J_2024_IEEEAccess_A_Literature_Survey_on_Sideslip_Angle_Estimation_Using_Vehicle_Dynamics_Based_Methods.pdf#page=7)|
|D05 前后轮旋转单轨|平面 3 + 轮转 2|D03 加 ωf ωr|δ Tf Tr|驱动漂移，左右轮被合并|分段 / 扩展|[R23](https://api.projectchrono.org/wheeled_tire.html) [R51](https://arxiv.org/abs/2306.06330)|
|D06 低速稳定离散单轨|指定离散模型|位姿、vx vy r|δ、加速指令|启停的低速候选，稳定条件要按原式重审|分段 / 扩展|[R04](https://arxiv.org/abs/2011.09612)|
|D07 运动学与动力学混合|模式依赖|含侧速、横摆率、转角与模式|加速度、转角速率|全速区候选，切换要处理隐状态|事件 / 扩展|[R39](https://f1tenth-gym-jax.readthedocs.io/en/latest/dynamics.html) [R61](https://arxiv.org/abs/2306.06862)|
|D08 含侧倾的单轨|平面 3 + 侧倾 1|D03 加 φ p|转角、纵向输入、抗侧倾力矩|横向载荷转移分析，无独立簧下轮跳|光滑 / 扩展|[R12](https://www.mdpi.com/1996-1073/14/9/2378) [R14](https://www.inderscience.com/info/e_inarticle.php?artid=112971)|
|W01 双轨独立轮力|平面 3|Xc Yc ψ vx vy r|各轮转角和纵向力|横摆力矩分配，不能测试锁止|分段 / 扩展|[R13](https://www.mdpi.com/2076-0825/10/8/184) [R23](https://api.projectchrono.org/wheeled_tire.html)|
|W02 双轨四轮旋转|平面 3 + 轮转 4|Xc Yc ψ vx vy r ω[4]|δ[4] Tnet[4]|左右分离附着和扭矩分配，首版无静摩擦锁止|分段 / 首版|[R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html) [R13](https://www.mdpi.com/2076-0825/10/8/184) [R23](https://api.projectchrono.org/wheeled_tire.html)|
|W03 带侧倾双轨|平面 3 + 侧倾 1 + 轮转 4|W02 加 φ p|四轮转角、力矩、主动侧倾力矩|侧倾耦合操稳，离地后需切换|分段 / 扩展|[R12](https://www.mdpi.com/1996-1073/14/9/2378) [R13](https://www.mdpi.com/2076-0825/10/8/184)|
|W04 簧上六自由度加四轮转动|车身 6 + 轮转 4|位姿、体速度、角速度、轮速|轮端输入、等效支撑元件|一种 10 DOF 定义，无独立簧下跳动|分段 / 扩展|[R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|W05 独驱独转底盘与执行器|W02 增广|轮速、转角、驱动和转向状态|每轮转角目标、驱动与制动指令|线控底盘与失效注入，需饱和和速率约束|事件 / 扩展|[R13](https://www.mdpi.com/2076-0825/10/8/184) [R46](https://autowarefoundation.github.io/autoware.universe_planning/pr-5661/simulator/simple_planning_simulator/)|

## 垂向、路面与多体

|编号与方案|运动或形式|代表状态|输入与条件|适用问题及限制|梯度 / 排期|依据|
|---|---|---|---|---|---|---|
|V01 四分之一车|簧上 + 簧下 2|zs zu 与导数|路高、悬架力|舒适性和轮跳，缺俯仰、侧倾|光滑 / 扩展|[R11](https://www.mdpi.com/2073-8994/13/12/2442) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|V02 纵向半车|起伏、俯仰 + 前后轮跳 2|4 个位移及速度|前后路高、悬架力|制动点头与前后相位，无左右差|光滑 / 扩展|[R11](https://www.mdpi.com/2073-8994/13/12/2442) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|V03 横向半车|起伏、侧倾 + 左右轮跳 2|4 个位移及速度|左右路高、悬架力|侧倾和不平路，无前后差|光滑 / 扩展|[R11](https://www.mdpi.com/2073-8994/13/12/2442) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|V04 垂向整车|起伏、侧倾、俯仰 + 轮跳 4|7 个位移及速度|四轮路高、可控阻尼|舒适性与轮荷，不能单独模拟转弯|光滑 / 扩展|[R11](https://www.mdpi.com/2073-8994/13/12/2442)|
|V05 操稳平顺耦合整车|车身 6 + 轮跳 4 + 轮转 4|车身位姿与速度、簧下位移速度、轮速|路形、转角、轮端力矩、悬架|轮荷转移和姿态，校核离地与行程|分段 / 扩展|[R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|V06 路面约束非平面车|依接触约束|路面坐标、相对姿态、切向速度|车轮输入、路面导数|坡顶、横坡、赛道，需检查法向约束|隐式 / 扩展|[R08](https://arxiv.org/abs/2204.09720) [R38](https://github.com/thomasfork/Nonplanar-Vehicle-Control)|
|V07 三维刚体与六分量力|自由体 6|位置、四元数、线速度、角速度|合力与合力矩|底盘内核，须另装接地和轮胎|光滑 / 扩展|[R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html) [R29](https://api.projectchrono.org/vehicle_models.html)|
|V08 LFDM 降阶系列|11 / 18 / 24，依原实现|按版本读取状态表|转向、驱动、制动|高速批仿对照，梯度按接口逐项核验|外部 / 外接|[R34](https://github.com/uwsbel/low-fidelity-dynamic-models) [R35](https://joss.theoj.org/papers/10.21105/joss.06548)|
|V09 约束多体与柔性多体|拓扑确定|q v、内部态和代数约束|铰链、衬套、接触、驱动|悬架运动学、整车试验，标定和求解成本高|外部 / 外接|[R29](https://api.projectchrono.org/vehicle_models.html) [R31](https://pypi.org/project/commonroad-vehicle-models/) [R36](https://github.com/TUMFTM/Open-Car-Dynamics) [R48](https://github.com/modelica/VehicleInterfaces)|
|V10 柔性胎与可变形地面耦合|场与接触|网格、土壤或颗粒、车体|扭矩与地形工况|越野沉陷与高频冲击，适合作离线参照|外部 / 外接|[R23](https://api.projectchrono.org/wheeled_tire.html) [R28](https://api.projectchrono.org/vehicle_terrain.html)|

## 重型、铰接、两轮与特种车辆

|编号与方案|运动或形式|代表状态|输入与条件|适用问题及限制|梯度 / 排期|依据|
|---|---|---|---|---|---|---|
|A01 单挂运动学|牵引车与 1 个铰角|牵引车位姿、速度、转角、铰角|牵引车转向与驱动|半挂泊车，需标明铰点在轴上还是偏置|分段 / 扩展|[R15](https://arxiv.org/abs/1605.04393) [R16](https://arxiv.org/abs/1912.06264)|
|A02 多挂与主动挂车转向|N 个铰接约束|基车状态、各铰角、各转角|各单元转向、牵引车速度|列车倒车和扫掠包络，检查折叠与自交|分段 / 扩展|[R15](https://arxiv.org/abs/1605.04393) [R16](https://arxiv.org/abs/1912.06264) [R18](https://www.jstage.jst.go.jp/article/jmtl/4/1/4_1_50/_article)|
|A03 牵引半挂动力学|多车体平面 + 铰接|车体速度、横摆率、铰角等独立量|方向、驱动及分轴制动力|高速摆振与折叠，需铰接反力和载荷|隐式 / 扩展|[R17](https://www.mdpi.com/2075-1702/10/8/716) [R18](https://www.jstage.jst.go.jp/article/jmtl/4/1/4_1_50/_article)|
|A04 含侧倾的重型列车|多体侧倾及俯仰可选|车体和悬架状态、铰接态|分轴制动、转角、路面|后向放大与侧翻趋势，载荷和轮荷是关键|隐式 / 扩展|[R17](https://www.mdpi.com/2075-1702/10/8/716) [R18](https://www.jstage.jst.go.jp/article/jmtl/4/1/4_1_50/_article)|
|A05 多轴刚性卡车 / 客车|平面或带侧倾 + n 轴|车身状态、各轴轮速与转角|各轴转向和驱制动力矩|轴组与双胎共存，等效轴会丢失磨滑|分段 / 扩展|[R14](https://www.inderscience.com/info/e_inarticle.php?artid=112971) [R29](https://api.projectchrono.org/vehicle_models.html)|
|A06 车架铰接转向工程车|前后车架与转向关节|两刚体速度、关节角与角速率|关节力矩或液压目标、轮端力矩|铲运与低速大转角，不能套用被动挂车|隐式 / 研究|[R16](https://arxiv.org/abs/1912.06264) [R29](https://api.projectchrono.org/vehicle_models.html)|
|B01 三轮车|三接触点|平面运动、轮速，可增侧倾|单轮或双轮转向、轮矩|正三轮和倒三轮需分别校核支撑多边形|分段 / 扩展|[R13](https://www.mdpi.com/2076-0825/10/8/184) [R22](https://control.ros.org/kilted/doc/ros2_controllers/steering_controllers_library/doc/userdoc.html)|
|B02 Whipple 自行车|定速侧倾与转向 2|φ δ φ̇ δ̇|侧倾和转向力矩|直立附近平衡与特征值，限小扰动|光滑 / 扩展|[R19](https://arendschwab.com/research/benchmarkbicycle/)|
|B03 摩托车及骑手|单辙多体|侧偏、横摆、侧倾、转向及骑手状态|转向力矩、油门、制动、身体动作|倾斜转弯、摆振和编织模态，需外倾效应|隐式 / 研究|[R19](https://arendschwab.com/research/benchmarkbicycle/) [R20](https://commons.princeton.edu/wp-content/uploads/sites/80/2018/08/stability-of-motorcycles.pdf#page=1)|
|B04 差速轮式底盘|理想纯滚动|X Y ψ，可加轮速|左右轮速|低速机器人基线，不描述多轮横向擦滑|光滑 / 扩展|[R06](https://www.lavalle.pl/planning/ch13.pdf#page=7) [R21](https://ieeexplore.ieee.org/abstract/document/6739470)|
|B05 滑移转向等效瞬心|运动学加滑移参数|位姿、可时变瞬心|左右侧速度|多轮与履带低速，参数受地面影响|分段 / 扩展|[R21](https://ieeexplore.ieee.org/abstract/document/6739470)|
|B06 履带及软土动力学|等效接触或履带链节|车体、履带速度、地形记忆|两侧驱动与张紧|转向阻力与沉陷，依赖独立土壤试验|外部 / 外接|[R21](https://ieeexplore.ieee.org/abstract/document/6739470) [R28](https://api.projectchrono.org/vehicle_terrain.html) [R29](https://api.projectchrono.org/vehicle_models.html)|

## 轮胎与接触部件

|编号与方案|运动或形式|代表状态|输入与条件|适用问题及限制|梯度 / 排期|依据|
|---|---|---|---|---|---|---|
|T01 线性侧偏刚度|代数|无内部态|α、轴或轮刚度|小侧偏基准，无饱和，必须声明轮或轴|光滑 / 首版|[R01](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325) [R33](https://pypi.org/project/vehicle-dynamics-sim/)|
|T02 摩擦圆 / 椭圆限幅|约束|无内部态|候选力、μ、Fz|检查合力或投影，不能独立预测滑移力|分段 / 首版|[R23](https://api.projectchrono.org/wheeled_tire.html) [R24](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)|
|T03 刷子 / Fiala|准静态|无内部态|侧偏、轮荷、摩擦，可附纵滑|解释粘着与滑动，联合滑移取决于版本|分段 / 扩展|[R23](https://api.projectchrono.org/wheeled_tire.html) [R25](https://www.tandfonline.com/doi/abs/10.1080/00423110412331282887)|
|T04 Dugoff|准静态|无内部态|纵滑、侧偏、轮荷、刚度与摩擦|简化联合滑移，需统一滑移率定义|分段 / 扩展|[R24](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)|
|T05 简化魔术公式|准静态|无内部态|滑移与 B C D E 系数|首版曲线拟合，搭配 T02，不等价于完整 MF|光滑 / 首版|[R23](https://api.projectchrono.org/wheeled_tire.html) [R33](https://pypi.org/project/vehicle-dynamics-sim/)|
|T06 完整系列 MF / PAC|版本相关|稳态代数，可加松弛状态|滑移、外倾、轮荷等，按版本|联合滑移与回正力矩，系数及版本须匹配|外部 / 外接|[R23](https://api.projectchrono.org/wheeled_tire.html) [R27](https://2023.help.altair.com/2023.1/hwdesktop/hwx/topics/motionview/MFTyre-MFSwift_Help.pdf#page=24)|
|T07 TMeasy / TMsimple|版本相关|滑移或变形状态视实现|速度、轮荷、参数曲线|操稳参考，基础版能力按版本核对|外部 / 外接|[R23](https://api.projectchrono.org/wheeled_tire.html)|
|T08 一阶松弛长度|每方向增广|有效滑移或轮胎力|稳态目标、速度、松弛长度|瞬态相位，零速冻结与起步需定义|分段 / 扩展|[R23](https://api.projectchrono.org/wheeled_tire.html) [R27](https://2023.help.altair.com/2023.1/hwdesktop/hwx/topics/motionview/MFTyre-MFSwift_Help.pdf#page=24)|
|T09 LuGre / 动态刷子|内部摩擦态|刷毛形变或分布态|相对速度、载荷与摩擦参数|预滑与粘滑，低速刚性与初态敏感|隐式 / 研究|[R25](https://www.tandfonline.com/doi/abs/10.1080/00423110412331282887) [R26](https://www.mdpi.com/2075-1702/13/11/1005)|
|T10 刚性环 / 包络接触|带束与接地印迹|环姿态、速度等|路形与轮辋运动|短波激励和障碍，检查频带及参数来源|外部 / 外接|[R23](https://api.projectchrono.org/wheeled_tire.html) [R27](https://2023.help.altair.com/2023.1/hwdesktop/hwx/topics/motionview/MFTyre-MFSwift_Help.pdf#page=24)|
|T11 刚性几何接触 / 柔性有限元胎|接触约束或场|碰撞体或节点状态|几何、材料、路面|接触和胎体变形，不能直接继承操稳力曲线|外部 / 外接|[R23](https://api.projectchrono.org/wheeled_tire.html) [R28](https://api.projectchrono.org/vehicle_terrain.html)|

## 学习增强与代理

|编号与方案|运动或形式|代表状态|输入与条件|适用问题及限制|梯度 / 排期|依据|
|---|---|---|---|---|---|---|
|N01 可辨识物理参数层|继承物理骨架|物理态，可含历史编码|动作、状态历史和先验|从质量或刚度等少数参数开始，检查相关性|光滑 / 扩展|[R49](https://arxiv.org/abs/2312.04374) [R50](https://github.com/linklab-uva/deep-dynamics)|
|N02 GP 残差|继承骨架|物理态和后验|工况及动作|小样本残差与不确定性，检验区间覆盖|光滑 / 扩展|[R52](https://arxiv.org/abs/1711.06586)|
|N03 神经轮胎力 / 神经 ODE|局部部件|轮胎内部潜态可选|滑移、轮荷、外倾与路况|非线性轮胎，需力界、耗散和域外检测|光滑 / 扩展|[R51](https://arxiv.org/abs/2306.06330)|
|N04 整车离散残差 / 流映射|离散|物理态、历史或记忆|状态、动作及步长|校正预测误差，禁止未经检验跨步长复用|光滑 / 扩展|[R54](https://arxiv.org/abs/2512.00289)|
|N05 Koopman / 升维 LPV|隐空间|可观测量和学习特征|动作与调度量|局部线性预测，检验长时漂移和可控性|光滑 / 研究|[R53](https://arxiv.org/abs/2603.17416)|
|N06 序列黑箱与概率集成|时序代理|历史、循环隐态或注意力上下文|动作、观测和环境|误差下界对照与多模态预测，干预外推需验证|分段 / 研究|[R49](https://arxiv.org/abs/2312.04374) [R54](https://arxiv.org/abs/2512.00289) [R58](https://arxiv.org/abs/2309.17080)|
|N07 物理自车与条件潜世界|混合生成|自车物理态、环境潜态和不确定性|自车动作、上下文与随机种子|闭环反事实，避免两个模块重复更新自车|分段 / 研究|[R57](https://arxiv.org/abs/2502.10012) [R58](https://arxiv.org/abs/2309.17080)|
