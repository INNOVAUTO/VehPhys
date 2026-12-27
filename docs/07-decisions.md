# 逐项审查与复用决定

[总设计](../DESIGN.md) · [原模型表](catalog.md) · [原始结果](../reports/evidence.json) · [文件清单](../third_party/sources.json)

68 项沿用最初的分类，包含变体和组件。下列状态按实际交付分类，和原先的路线优先级分开。方程表示有状态布局、连续右端和批量步进，可微性仅做过合成点检查。部件表示可调用原语。实验表示跑过专门例子。外接为拟使用的独立参考，部分做过接口探测。设计为保留的后续方案。未接入部分没有被计入已实现的模型。每行最后一列是本轮复核或相关背景，完整初始依据见模型表。


## 几何与运动学

|编号与对象|阶段|采用方式|证据或待验事项|参考|
|---|---|---|---|---|
|G01 Dubins / Reeds–Shepp|设计|按前进或允许倒车选 Dubins 或 Reeds–Shepp，路径层输出曲率分段|检查终点、最小半径和换向停车，禁止直接下发跳变曲率|[R07](https://lavalle.pl/planning/book.pdf#page=450)|
|G02 笛卡尔质点|方程|二重积分质点，世界系加速度，另存 CommonRoad Control 的对照包|恒加速抛物线精确解，不能以速度方向代替车身姿态|[R113](https://github.com/CommonRoad/commonroad-control)|
|G03 航向质点 / unicycle|方程|航向速度运动学，作为动作语义基线|零速原地转向的反例，汽车任务拒绝|[R40](https://github.com/inverted-ai/torchdrivesim)|
|G04 CV / CA / CTRV / CTRA|方程|用 CTRA 六状态特例覆盖零转率或零加速度，空输入张量|检查 r 趋零时解连续，后续加入过程噪声|[R06](https://www.lavalle.pl/planning/ch13.pdf#page=7)|
|G05 带附着约束质点 / g-g-v|设计|以速度和法向载荷索引加速度可行域，ApexSim 作圈速参照|补齐轮胎温度、气动、路面条件后再插值|[R119](https://github.com/pzimbrod/apexsim)|
|K01 后轴运动学单轨|方程|后轴速度和直接前轮角，K03 固定角特例|倒车圆弧、零速及转角边界|[R124](https://pypi.org/project/commonroad-vehicle-models/3.0.2/)|
|K02 质心运动学单轨|方程|质心有符号速率，后轴纯滚动，速度方向偏转|与 K01 做参考点和速率变换后再比较|[R126](https://highway-env.farama.org/v1.11/_modules/highway_env/vehicle/kinematics/)|
|K03 后轴带转角状态单轨|方程|采用后轴状态，映射 CommonRoad KS 的控制及状态顺序|已对照受限域内的前进与倒车，超限行为独立测试|[R124](https://pypi.org/project/commonroad-vehicle-models/3.0.2/)|
|K04 曲率与加加速度扩展|方程|直接积分曲率和纵向加速度，输入为 jerk 和曲率率|验算等效转角速率，当前只限制角度，需独立速率门控|[R03](https://arxiv.org/abs/1804.08290)|
|K05 双轨 Ackermann 几何|设计|由瞬心解各轮内外转角，连接转向标定|检查轮轴延长线交点及近零曲率分支|[R22](https://control.ros.org/kilted/doc/ros2_controllers/steering_controllers_library/doc/userdoc.html)|
|K06 前后轴转向单轨|方程|前后轴可转向，原生输入为体轴速度导数和两角速率|同相蟹行时横摆为零，工程车需另加转角同步|[R13](https://www.mdpi.com/2076-0825/10/8/184)|
|K07 带一阶响应和纯时延的单轨|设计|纯滞后队列加一阶执行器，参数按转向方向标定|阶跃延迟与过冲分开拟合，整数队列索引不求导|[R127](https://arxiv.org/abs/2105.04529)|

## 纵向、操稳与车轮

|编号与对象|阶段|采用方式|证据或待验事项|参考|
|---|---|---|---|---|
|L01 纵向阻力模型|方程|相对风速阻力、带符号坡角、滚阻和轮端合力|无静止保持和热衰减，长坡只作外力与能量初筛|[R30](https://www.nlr.gov/transportation/fastsim)|
|L02 单轮制动 / 牵引|方程|简化单轮纵滑与附着限制，m 必须填该轮承担的等效质量|前滚方向功率检查，抱死重启需增加事件|[R24](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)|
|L03 动力总成与能量流|外接|以 FASTSim 能量流对照电耗，另需前向电机与制动力图|确认循环倒推与前向预测的因果区别，再做 SOC 闭合|[R30](https://www.nlr.gov/transportation/fastsim)|
|D01 定速线性单轨|方程|U 为已知工况，闭式稳态与精确离散对照|已核对稳态和合成参数回收，未覆盖低速|[R02](https://ieeexplore.ieee.org/document/7225830/)|
|D02 路径误差线性 / LPV 单轨|方程|小误差路径线性化，U 为调度量，曲率前馈|小误差直道与 D01 同步，投影多解由外层处理|[R09](https://commonroad.in.tum.de/tools/commonroad-clcs/)|
|D03 非线性动力学单轨|方程|共享平面牛顿欧拉内核，对齐 VDSim DOF2 的六维导数|对照仅限无风阻无饱和九点，非轮速模型|[R33](https://pypi.org/project/vehicle-dynamics-sim/)|
|D04 速率与侧偏角单轨|方程|对 D03 作 V、β 变量代换，保留同一轮胎定律|前滚非奇异点链式导数已测，跨零改用 vx、vy|[R55](https://re.public.polimi.it/bitstream/11311/1266470/1/J_2024_IEEEAccess_A_Literature_Survey_on_Sideslip_Angle_Estimation_Using_Vehicle_Dynamics_Based_Methods.pdf#page=7)|
|D05 前后轮旋转单轨|方程|整轴轮速、轮矩、惯量和纵滑刚度按两轮聚合|与 CommonRoad STD 只作同类对照，不共享滑移定义|[R124](https://pypi.org/project/commonroad-vehicle-models/3.0.2/)|
|D06 低速稳定离散单轨|设计|按论文单独实现低速离散映射，不能从任意 RK 求解器推断稳定性|核对步长和速度条件，设置连续启停回归|[R04](https://arxiv.org/abs/2011.09612)|
|D07 运动学与动力学混合|设计|硬切换作评测，平滑过渡仅用于训练试验|测滞回、隐状态重置、跨界梯度及切换能量|[R39](https://f1tenth-gym-jax.readthedocs.io/en/latest/dynamics.html)|
|D08 含侧倾的单轨|设计|增加簧上侧倾模态与侧向力反馈|缺滚心高度与刚阻尼数据时不发布侧翻预测|[R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|W01 双轨独立轮力|方程|各轮直接请求纵向力，四角独立转向|对称时与 D03 的特例对照通过，不能识别 ABS|[R13](https://www.mdpi.com/2076-0825/10/8/184)|
|W02 双轨四轮旋转|方程|各轮自转和净扭矩，逐轮摩擦圆，静态轮荷|镜像与分离附着检验，VDSim DOF7 仅接口探针|[R33](https://pypi.org/project/vehicle-dynamics-sim/)|
|W03 带侧倾双轨|设计|W02 加侧倾方程和前后轴载荷分配|必须守恒垂向力和翻滚力矩，离地切换模型|[R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|W04 簧上六自由度加四轮转动|外接|VDSim DOF10 的 16 状态实现，已执行静态单点|先核对俯仰和侧倾角序、悬架支承和零点|[R33](https://pypi.org/project/vehicle-dynamics-sim/)|
|W05 独驱独转底盘与执行器|设计|组合 W02、多转角执行器及扭矩分配器|轮角延迟、单轮失效及控制分配残差独立记录|[R13](https://www.mdpi.com/2076-0825/10/8/184)|

## 垂向、路面与多体

|编号与对象|阶段|采用方式|证据或待验事项|参考|
|---|---|---|---|---|
|V01 四分之一车|方程|静平衡扰动坐标，路高和悬架主动力|查静平衡与初始轮跳，离地不在有效域|[R122](https://www.mdpi.com/2079-9292/10/17/2120)|
|V02 纵向半车|方程|前后半车，以整轴对称和两倍单角力计算车身响应|核对前轮突起俯仰符号、前后时延，不移植 GPL 代码|[R118](https://github.com/nrsyed/half-car)|
|V03 横向半车|方程|横向半车，前后同侧等激励，侧倾与跳动|左右互换侧倾反号，轴组差异需 V04|[R122](https://www.mdpi.com/2079-9292/10/17/2120)|
|V04 垂向整车|方程|四角连接矩阵汇总起伏、侧倾、俯仰，14 状态|当前独立路高激励，需导入实测双轮迹再校核共振|[R11](https://www.mdpi.com/2073-8994/13/12/2442)|
|V05 操稳平顺耦合整车|设计|将轮跳和轮转接入空间车身，垂向不再固定静载|法向平衡、悬架限位、单边接触均应验收|[R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html)|
|V06 路面约束非平面车|外接|参考非平面参数曲面约束，另设局部法向|坡顶脱离后终止约束模式，验证曲面导数与坐标|[R38](https://github.com/thomasfork/Nonplanar-Vehicle-Control)|
|V07 三维刚体与六分量力|设计|六分量外力与力矩，姿态在旋转群上积分|零力自由体动量及四元数单位模检验|[R10](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html)|
|V08 LFDM 降阶系列|外接|LFDM 11、18、24 依外部模型的状态表分别建桥|核对具体构建的 CPU 参数灵敏度和 GPU 可用项|[R34](https://github.com/uwsbel/low-fidelity-dynamic-models)|
|V09 约束多体与柔性多体|外接|CommonRoad MB 29 状态导数已探测，Chrono 用于多体扩展|单点有限不说明全程稳定，需独立接触和多体校核|[R116](https://github.com/projectchrono/chrono)|
|V10 柔性胎与可变形地面耦合|外接|SCM、颗粒或连续体按材料选，土壤应力原语已写|目前仅测试压力与剪切幅值，未做网格演化和牵引标定|[R28](https://api.projectchrono.org/vehicle_terrain.html)|

## 重型、铰接、两轮与特种车辆

|编号与对象|阶段|采用方式|证据或待验事项|参考|
|---|---|---|---|---|
|A01 单挂运动学|方程|轴上铰点，γ 定义为牵引车航向减挂车航向，反号映射 CommonRoad|倒车扰动增长与前进轨迹已比，偏置铰点待扩展|[R124](https://pypi.org/project/commonroad-vehicle-models/3.0.2/)|
|A02 多挂与主动挂车转向|设计|逐级传递铰接速度并引入主动挂轴转角|检验折叠、自交和倒车可控性|[R16](https://arxiv.org/abs/1912.06264)|
|A03 牵引半挂动力学|设计|以约束反力耦合牵引车与挂车平面刚体|验证铰点速度连续和作用反作用，高速摆振需实车|[R17](https://www.mdpi.com/2075-1702/10/8/716)|
|A04 含侧倾的重型列车|设计|在 A03 上加入侧倾和多单元悬架，按载荷重算惯量|验收后向放大和轮荷卸载，不能靠静态模型给侧翻阈值|[R18](https://www.jstage.jst.go.jp/article/jmtl/4/1/4_1_50/_article)|
|A05 多轴刚性卡车 / 客车|外接|Chrono 卡车和客车模板，分离轴、轮毂和接触斑|对照双胎载荷、转向相位和扫掠|[R29](https://api.projectchrono.org/vehicle_models.html)|
|A06 车架铰接转向工程车|设计|前后车架关节与液压驱动独立建模|先补关节参数和转向压力，不能复用被动挂车控制|[R29](https://api.projectchrono.org/vehicle_models.html)|
|B01 三轮车|设计|映射三轮布置与支撑多边形，分别处理单轮在前或后|正倒三轮的侧倾边界与轮荷实测|[R22](https://control.ros.org/kilted/doc/ros2_controllers/steering_controllers_library/doc/userdoc.html)|
|B02 Whipple 自行车|部件|DTK 标准矩阵加 Torch 二阶方程，另存 BicycleParameters 供参数对照|与基准状态矩阵比五档速度，当前没有骑手或非线性接地|[R117](https://pypi.org/project/DynamicistToolKit/) [R114](https://github.com/moorepants/BicycleParameters)|
|B03 摩托车及骑手|设计|引入外倾推力、转向轴和骑手，先辨识模态|摆振和编织模态随速度变化需独立数据|[R20](https://commons.princeton.edu/wp-content/uploads/sites/80/2018/08/stability-of-motorcycles.pdf#page=1)|
|B04 差速轮式底盘|方程|左右轮周向速度作为输入，理想差速纯滚动|等速直线、反向原地转向，滑移车不直接套用|[R21](https://ieeexplore.ieee.org/abstract/document/6739470)|
|B05 滑移转向等效瞬心|设计|按地面估计瞬心和等效轮距|在不同地块和胎压上量化里程偏差|[R21](https://ieeexplore.ieee.org/abstract/document/6739470)|
|B06 履带及软土动力学|外接|Chrono 履带接触，软地需可写介质状态|车辙复驶、滑转和推土阻力实测|[R28](https://api.projectchrono.org/vehicle_terrain.html)|

## 轮胎与接触部件

|编号与对象|阶段|采用方式|证据或待验事项|参考|
|---|---|---|---|---|
|T01 线性侧偏刚度|部件|轴级刚度，双轨每轮折半|线性域内核对符号和小角斜率|[R02](https://ieeexplore.ieee.org/document/7225830/)|
|T02 摩擦圆 / 椭圆限幅|部件|各向同性径向投影，保留未限幅需求|检查零容量、零滑移、耗散，未实现各向异性椭圆|[R24](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)|
|T03 刷子 / Fiala|部件|纯侧偏 Fiala 多项式配合独立限幅|检查奇对称与平台，不能替代完整联合滑移|[R121](https://ddl.stanford.edu/sites/g/files/sbiybj25996/files/media/file/marty_avec2018_fullpaper_0.pdf#page=2)|
|T04 Dugoff|部件|Dugoff 代数原语，分母采用 1+κ，输出有效掩码|锁止点排除，未接到轮速求解器，待台架验证|[R120](https://www.mdpi.com/1424-8220/25/7/2234)|
|T05 简化魔术公式|部件|纯侧向简化 MF，B 由零点刚度和 D 推出|仅为合成曲线，不能与厂商 .tir 互换|[R23](https://api.projectchrono.org/wheeled_tire.html)|
|T06 完整系列 MF / PAC|外接|CommonRoad STD 已调用其轮胎代码，另查 GPL 的 MF 库|核对版本、联合滑移、回正力矩和系数许可后再封装|[R115](https://github.com/teasit/magic-formula-tyre-library)|
|T07 TMeasy / TMsimple|外接|通过 Chrono 的 TMeasy 或 TMsimple 接口对照|不同版本参数含义与暂态能力分别登记|[R116](https://github.com/projectchrono/chrono)|
|T08 一阶松弛长度|部件|冻结目标和速度时的一阶精确松弛，状态由调用者保存|零速冻结不包含静摩擦，正反转需重置策略|[R123](https://publications.lib.chalmers.se/records/fulltext/f1ad64e00b09a46c516e11496319a7c0.pdf#page=63)|
|T09 LuGre / 动态刷子|设计|动态刷子增加接触内态和储能项|粘滑及卸载试验，检查功率加储能收支|[R25](https://www.tandfonline.com/doi/abs/10.1080/00423110412331282887)|
|T10 刚性环 / 包络接触|外接|环模型或几何包络分离实现，先验证短波响应|按许可和适用频带选型，不能由准静态曲线推高频特性|[R27](https://2023.help.altair.com/2023.1/hwdesktop/hwx/topics/motionview/MFTyre-MFSwift_Help.pdf#page=24)|
|T11 刚性几何接触 / 柔性有限元胎|外接|刚体及柔性胎通过多体接触接口|网格收敛、材料和地形配对，未验证梯度|[R116](https://github.com/projectchrono/chrono)|

## 学习增强与代理

|编号与对象|阶段|采用方式|证据或待验事项|参考|
|---|---|---|---|---|
|N01 可辨识物理参数层|实验|D01 单参数辨识，三档速度训练、另一档验证|仅验证合成可恢复性，真实参数要做可辨识性分析|[R49](https://arxiv.org/abs/2312.04374)|
|N02 GP 残差|设计|GP 学残差和方差，保留物理基线|按道路留出检验置信区间覆盖率和算力|[R52](https://arxiv.org/abs/1711.06586)|
|N03 神经轮胎力 / 神经 ODE|设计|神经力律接在轮胎端口并保留合力约束|检查无载零力、被动功率和极限外推|[R51](https://arxiv.org/abs/2306.06330)|
|N04 整车离散残差 / 流映射|设计|残差在离散推进后校正，绑定步长与输入保持|检验步长变化时误差，禁止任意跨步长复用|[R54](https://arxiv.org/abs/2512.00289)|
|N05 Koopman / 升维 LPV|设计|升维状态加解码器，输出物理观测供复核|检验长时谱稳定性和可控性|[R53](https://arxiv.org/abs/2603.17416)|
|N06 序列黑箱与概率集成|设计|历史模型集成仅作对照，同步、切分和观测口径相同|预测区间和干预外推分开验收|[R54](https://arxiv.org/abs/2512.00289)|
|N07 物理自车与条件潜世界|设计|自车唯一物理写入，环境潜状态按已执行动作推进|分支共享初态与随机数，拒绝未来自车日志泄漏|[R57](https://arxiv.org/abs/2502.10012)|
