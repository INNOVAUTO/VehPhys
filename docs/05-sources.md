# 文献、软件和数据证据索引

[返回总览](../README.md) · 资料核对日期 2026-12-27

## 怎样使用

每个编号链接到原论文、摘要页、标准目录、官方文档、数据说明或代码仓库。编号用于追溯建模依据和可比较的实现。目录的具体状态顺序、优先级、求导策略和测试阈值由本方案提出。引用相关研究不代表作者使用相同接口，也不代表实现已在本地通过验证。

调研按主题检索，先从模型综述和规划控制比较研究出发，再按车型拓扑、轮胎与接触、低速数值、学习与灵敏度、软件和数据反查。关键词包括 vehicle model fidelity、dynamic bicycle low speed、double track wheel dynamics、articulated multi-axle、ride 7 DOF、combined slip、nonplanar、differentiable simulation、vehicle system identification 和 analytic world models。优先采用原作者、发布机构或维护者资料。相同工作的论文和仓库可各占一项。选择范围以能说明模型取舍、能复现或能界定接口为主。

这是面向工具设计的范围调研，未进行系统综述的去重统计或定量元分析。部分依据仅核对摘要、官方目录或公开摘录。标准目录只支持试验主题和范围，不能据此宣称标准符合性。软件页面会更新，真正复用时应保存提交、发行版、许可证文件和数据条款快照。本轮核对了六份第三方发行包，随项目保留其中五份。另从六个仓库选取 29 份源码与许可文件，逐一核对 Git blob 摘要，见[复用记录](../third_party/README.md)。

## 建模、有效域和坐标

|编号|来源|本调研用处|
|---|---|---|
|R01|[SAE 2024 车辆模型综述](https://saemobilus.sae.org/papers/a-survey-vehicle-dynamics-models-autonomous-driving-2024-01-2325)|总览从几何到多自由度的谱系，摘要。|
|R02|[Kong 等，运动学与动力学模型](https://ieeexplore.ieee.org/document/7225830/)|控制设计中的模型误差和离散化，论文条目。|
|R03|[Polack 等，规划与控制一致性](https://arxiv.org/abs/1804.08290)|随速约束的规划思想，预印本。|
|R04|[Ge 等，低速动态单轨离散化](https://arxiv.org/abs/2011.09612)|后向 Euler 思路与稳定条件限于文中模型。|
|R05|[障碍规避 MPC 的模型精度研究](https://www.tandfonline.com/doi/abs/10.1080/00423114.2016.1223863)|任务和模型保真度的关系，摘要。|
|R06|[LaValle，Planning Algorithms 第 13 章](https://www.lavalle.pl/planning/ch13.pdf#page=7)|非完整约束、简单车辆和拖挂系统。|
|R07|[LaValle，第 15 章](https://lavalle.pl/planning/book.pdf#page=450)|Dubins 与 Reeds–Shepp 路径族。|
|R08|[Fork 等，非平面车辆与最优控制](https://arxiv.org/abs/2204.09720)|路面参数化与路面约束。|
|R09|[CommonRoad CLCS](https://commonroad.in.tum.de/tools/commonroad-clcs/)|路径坐标与投影域。|

## 车身、底盘与特殊车辆

|编号|来源|本调研用处|
|---|---|---|
|R10|[Vehicle Dynamics Blockset 模板](https://in.mathworks.com/help/vdynblks/ug/vehicle-dynamics-blockset-project-templates.html)|3、7、14 自由度的结构拆分。|
|R11|[全车半主动悬架研究](https://www.mdpi.com/2073-8994/13/12/2442)|另一种 7 自由度，见文中图 1 及说明。|
|R12|[含悬架动力学的轮胎法向载荷估计](https://www.mdpi.com/1996-1073/14/9/2378)|垂向力与悬架动态。|
|R13|[四轮独驱独转电动车综述](https://www.mdpi.com/2076-0825/10/8/184)|底盘构型与分配控制。|
|R14|[多轴转向操纵研究](https://www.inderscience.com/info/e_inarticle.php?artid=112971)|轴数、转向延迟和侧倾，摘要。|
|R15|[一般双挂倒车控制](https://arxiv.org/abs/1605.04393)|含偏置铰点的倒车。|
|R16|[多转向铰接车运动规划](https://arxiv.org/abs/1912.06264)|主动挂车转向与结构约束。|
|R17|[牵引半挂车高速横向稳定性](https://www.mdpi.com/2075-1702/10/8/716)|侧倾、载荷变化与后向放大。|
|R18|[多铰接多轴车辆方向稳定性](https://www.jstage.jst.go.jp/article/jmtl/4/1/4_1_50/_article)|多单元列车。|
|R19|[Carvallo–Whipple 自行车基准](https://arendschwab.com/research/benchmarkbicycle/)|侧倾和转向模态，可作数值复核。|
|R20|[Sharp，摩托车稳定与控制](https://commons.princeton.edu/wp-content/uploads/sites/80/2018/08/stability-of-motorcycles.pdf#page=1)|单辙两轮动力学的基础文献。|
|R21|[滑移转向车实验运动学建模](https://ieeexplore.ieee.org/abstract/document/6739470)|轮式与履带式转向的等效运动学。|
|R22|[ROS 2 转向控制器库](https://control.ros.org/kilted/doc/ros2_controllers/steering_controllers_library/doc/userdoc.html)|自行车式、三轮与 Ackermann 接口。|

## 轮胎、地面、车辆模板与能耗

|编号|来源|本调研用处|
|---|---|---|
|R23|[Chrono 轮胎模型文档](https://api.projectchrono.org/wheeled_tire.html)|模型族、接触和版本实现差异。|
|R24|[Dugoff 等，SAE 700377](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)|轮胎牵引与纵横向组合，论文条目。|
|R25|[三维刷子动态轮胎摩擦模型](https://www.tandfonline.com/doi/abs/10.1080/00423110412331282887)|动态摩擦建模，论文条目。|
|R26|[胎路摩擦综述](https://www.mdpi.com/2075-1702/13/11/1005)|摩擦机理与 LuGre 等模型。|
|R27|[MF-Tyre 与 MF-Swift 文档](https://2023.help.altair.com/2023.1/hwdesktop/hwx/topics/motionview/MFTyre-MFSwift_Help.pdf#page=24)|不同模式的动态效应，产品资料。|
|R28|[Chrono 地形文档](https://api.projectchrono.org/vehicle_terrain.html)|刚性路面、SCM、颗粒及连续介质。|
|R29|[Chrono 车辆模板](https://api.projectchrono.org/vehicle_models.html)|轿车、城市客车、卡车、履带等。|
|R30|[FASTSim](https://www.nlr.gov/transportation/fastsim)|动力总成与能耗仿真定位。|

## 开源实现与仿真生态

|编号|来源|本调研用处|
|---|---|---|
|R31|[CommonRoad Vehicle Models](https://pypi.org/project/commonroad-vehicle-models/)|模型、参数、初始化与包的许可标注。|
|R32|[CommonRoad Drivability Checker 源码文档](https://commonroad.in.tum.de/docs/commonroad-drivability-checker/sphinx/_modules/commonroad_dc/feasibility/vehicle_dynamics.html)|状态转换、输入约束与可行性接口。|
|R33|[VDSim 软件包](https://pypi.org/project/vehicle-dynamics-sim/)|页面描述含 Torch，实查 0.1.2 wheel 仅确认 NumPy 模型层。|
|R34|[UW–Madison LFDM 代码](https://github.com/uwsbel/low-fidelity-dynamic-models)|11、18、24 DOF，CPU 与 CUDA，灵敏度能力。|
|R35|[LFDM 的 JOSS 论文](https://joss.theoj.org/papers/10.21105/joss.06548)|降阶模型库的软件论文。|
|R36|[TUM Open Car Dynamics](https://github.com/TUMFTM/Open-Car-Dynamics)|模块组合、参数可用性说明和许可。|
|R37|[OpenVD Lateral](https://github.com/andresmendes/Vehicle-Dynamics-Lateral)|横向车辆模型的开放实现。|
|R38|[Nonplanar Vehicle Control](https://github.com/thomasfork/Nonplanar-Vehicle-Control)|非平面建模和最优控制参考实现。|
|R39|[F1TENTH Gym JAX 动力学文档](https://f1tenth-gym-jax.readthedocs.io/en/latest/dynamics.html)|低速切换、平滑过渡和动作限制。|
|R40|[TorchDriveSim](https://github.com/inverted-ai/torchdrivesim)|可微运动学及观测。|
|R41|[Waymax 仓库](https://github.com/waymo-research/waymax)|多智能体仿真、对象级场景和使用条款入口。|
|R42|[Waymax 自行车模型文档](https://waymo-research.github.io/waymax/docs/autoapi/waymax/dynamics/bicycle_model/index.html)|曲率动作、归一化与动作反演。|
|R43|[GPUDrive](https://arxiv.org/abs/2408.01584)|多智能体强化学习仿真，预印本。|
|R44|[CARLA 的 Chrono 集成说明](https://carla.readthedocs.io/en/latest/tuto_G_chrono/)|子步、文件及碰撞回退限制。|
|R45|[腾讯 TAD Sim](https://github.com/Tencent/TAD_Sim)|自动驾驶闭环集成平台。|
|R46|[Autoware 简易规划仿真器](https://autowarefoundation.github.io/autoware.universe_planning/pr-5661/simulator/simple_planning_simulator/)|历史文档中的执行器一阶响应与时延。|
|R47|[Fastest-lap](https://github.com/juanmanzanero/fastest-lap)|车辆性能和圈速最优控制参考。|
|R48|[Modelica VehicleInterfaces](https://github.com/modelica/VehicleInterfaces)|部件连接与接口复用。|

## 学习、状态估计与世界模型

|编号|来源|本调研用处|
|---|---|---|
|R49|[Deep Dynamics 论文](https://arxiv.org/abs/2312.04374)|物理约束参数辨识思路。|
|R50|[Deep Dynamics 仓库](https://github.com/linklab-uva/deep-dynamics)|历史窗口、参数界与代码许可。|
|R51|[学习轮胎力的自主漂移研究](https://arxiv.org/abs/2306.06330)|神经常微分方程和轮胎参数化。|
|R52|[微型赛车的高斯过程 NMPC](https://arxiv.org/abs/1711.06586)|误差建模与不确定性。|
|R53|[分布式电驱卡车上的混合 Koopman 模型](https://arxiv.org/abs/2603.17416)|升维线性动力学方向，预印本。|
|R54|[数据驱动的车辆动力学校正](https://arxiv.org/abs/2512.00289)|对输入时变系统拟合流映射，预印本。|
|R55|[基于车辆动力学的质心侧偏角估计综述](https://re.public.polimi.it/bitstream/11311/1266470/1/J_2024_IEEEAccess_A_Literature_Survey_on_Sideslip_Angle_Estimation_Using_Vehicle_Dynamics_Based_Methods.pdf#page=7)|状态估计与可观测性。|
|R56|[DiffStack](https://github.com/NVlabs/diffstack)|预测、规划与控制之间的梯度。|
|R57|[Analytic World Models](https://arxiv.org/abs/2502.10012)|相对里程计、规划与逆问题。|
|R58|[GAIA-1](https://arxiv.org/abs/2309.17080)|动作条件生成式驾驶世界模型。|
|R59|[ChatScene](https://arxiv.org/abs/2405.14062)|语言模型参与场景生成的实例。|

## 梯度、数值计算与强化学习接口

|编号|来源|本调研用处|
|---|---|---|
|R60|[接触模拟器的梯度正确性研究](https://arxiv.org/abs/2207.05060)|正向可运行仍可能有错误梯度。|
|R61|[混合动力系统的盐跃矩阵](https://arxiv.org/abs/2306.06862)|事件时间与重置灵敏度。|
|R62|[PyTorch 函数变换入门](https://docs.pytorch.org/docs/stable/func.whirlwind_tour.html)|批量、导数变换。|
|R63|[torch.func 的限制](https://docs.pytorch.org/docs/main/func.ux_limitations.html)|纯函数、自动微分变换的组合限制。|
|R64|[PyTorch 自动微分机制](https://docs.pytorch.org/docs/stable/notes/autograd.html)|不可微点、无效除法与掩码。|
|R65|[JAX 自动微分和向量化](https://docs.jax.dev/en/latest/101/transformations.html)|可选后端。|
|R66|[JAX scan](https://docs.jax.dev/en/latest/_autosummary/jax.lax.scan.html)|序列计算的静态形状要求。|
|R67|[CasADi 文档](https://web.casadi.org/docs/index.html)|符号表达、积分与优化。|
|R68|[SUNDIALS IDAS](https://sundials.readthedocs.io/en/latest/idas/Mathematics_link.html)|微分代数方程与灵敏度。|
|R69|[Gymnasium 环境接口](https://gymnasium.farama.org/api/env/)|终止和截断。|

## 约定、互操作与试验主题

|编号|来源|本调研用处|
|---|---|---|
|R70|[ROS REP 103](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)|单位及坐标约定。|
|R71|[ISO 8855:2011 公开目录](https://www.iso.org/standard/51180.html)|车辆动力学术语范围。|
|R72|[ASAM OpenDRIVE](https://www.asam.net/standards/detail/opendrive/)|路网与道路几何。|
|R73|[ASAM OpenCRG](https://www.asam.net/standards/detail/opencrg/)|路面细节。|
|R74|[ASAM OpenSCENARIO XML](https://www.asam.net/standards/detail/openscenario-xml/)|场景描述。|
|R75|[ASAM OSI](https://www.asam.net/standards/detail/osi/)|仿真真值与传感器接口。|
|R76|[FMI 3.0 规范](https://fmi-standard.org/docs/3.0/)|模型交换、联合仿真及导数接口。|
|R77|[ISO 4138:2021 公开目录](https://www.iso.org/standard/81710.html)|稳态圆周试验主题。|
|R78|[ISO 7401:2011 公开目录](https://www.iso.org/standard/54144.html)|瞬态横向响应主题。|
|R79|[ISO 3888-2:2025 公开目录](https://www.iso.org/standard/86381.html)|紧急变线障碍规避场地主题。|

## 数据、参数与代码核查

|编号|来源|本调研用处|
|---|---|---|
|R80|[KIT 多路面操纵试验数据说明](https://publikationen.bibliothek.kit.edu/1000192628)|车辆、测试范围、采样、量测和文件格式。|
|R81|[UAHL-RevStED](https://github.com/MB-Team-THI/UAHL-RevStED)|带光学参考的状态估计样例，注意样本长度。|
|R82|[RACECAR](https://github.com/linklab-uva/RACECAR_DATA)|全尺寸高速赛车多模态记录及读取说明。|
|R83|[Calspan FSAE TTC](https://calspan.com/automotive/fsae-ttc)|轮胎试验数据获取条件入口。|
|R84|[VDSim 代码仓库](https://github.com/fabien-lionti/vdsim)|实现与依赖审计的起点。|

## 道路、工业场站、寒区与行星地表

|编号|来源|本调研用处|
|---|---|---|
|R85|[FHWA，铺面纹理测量](https://infotechnology.fhwa.dot.gov/circular-texture-meter/)|微观纹理、宏观排水与测量指标。|
|R86|[FHWA，湿天气驾驶与道路特征](https://highways.fhwa.dot.gov/safety/speed-management/guidelines-use-variable-speed-limit-systems-wet-weather/chapter-2-driver)|水膜、速度、胎面与排水关系，不能由材料名确定附着。|
|R87|[ISO 8608:2016 公开目录](https://www.iso.org/standard/71202.html)|路面轮廓测量数据报告范围，不给出通用摩擦系数。|
|R88|[PIANC，集装箱码头铺面设计与养护](https://www.pianc.org/publication/design-and-maintenance-of-container-terminal-pavements/)|重轮载、重复轮迹、转弯及制动。|
|R89|[APM Terminals Maasvlakte II](https://www2.apmterminals.com/en/maasvlakte/about/our-terminal)|自动化作业区与吊装流程的运营实例。|
|R90|[美国矿务局，露天矿运输道路设计手册](https://stacks.cdc.gov/view/cdc/8915/cdc_8915_DS1.pdf?download-document-submit=Download#page=5)|道路纵横断面、坡度、载荷和制动的耦合，历史资料。|
|R91|[矿用运输道路滚阻与铺面状态研究](https://www.tandfonline.com/doi/abs/10.1080/14488353.2018.1443376)|纹理、粗糙度、挠度与矿卡滚阻，摘要。|
|R92|[地下矿山定位技术综述](https://stacks.cdc.gov/view/cdc/222528)|GNSS 不可用与替代定位，公开摘要。|
|R93|[Rubber–ice friction](https://www.sciopen.com/article/10.1007/s40544-022-0715-5?issn=2223-7690)|橡胶试块在不同温度和滑动速度下的冰面摩擦，非整胎标定。|
|R94|[CRREL，Wheels and Tracks in Snow](https://erdc-library.erdc.dren.mil/bitstream/11681/9109/1/CRREL-90-9.pdf#page=32)|雪强度、密度、深度、压实与牵引，公开节选。|
|R95|[ERDC，极地运输雪橇实测](https://erdc-library.erdc.dren.mil/bitstreams/34e52882-ef72-4190-808b-7c330a9fc9e8/download#page=6)|南极牵引、雪橇阻力与雪面状态，公开节选。|
|R96|[加拿大西北地区冰路管理指南](https://www.inf.gov.nt.ca/sites/inf/files/resources/0016-001_norex_ice_road_constr._web.pdf#page=35)|水上冰盖需专门评估和持续监测，非本库通行依据。|
|R97|[NSIDC，冻结地面科学](https://nsidc.org/learn/parts-cryosphere/frozen-ground-permafrost/science-frozen-ground)|冻胀和融沉导致的路面几何变化。|
|R98|[美国能源部，寒冷环境下的电动车](https://www.energy.gov/articles/winterizing-your-electric-vehicle)|低温与电池性能的关联，不作为功率曲线。|
|R99|[DLR，星球车轮地相互作用建模](https://elib.dlr.de/97357/1/__rm-samba01_userdir_project_RST_Dokumente_Unsere%20Paper_ECCOMAS_2015_paper_Full_Paper_Lichtenheldt_Hellerer.pdf#page=4)|剪切位移、土壤变形和轮齿，论文节选。|
|R100|[Niksirat，低重力下轮土相互作用](https://spectrum.library.concordia.ca/id/eprint/985320/)|抛物线飞行试验，同轮载不保证同牵引。|
|R101|[NASA，月球环境](https://science.nasa.gov/moon/facts/)|外逸层、月壤和热环境。|
|R102|[NASA，Moon Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html)|月表重力近似值。|
|R103|[NASA，月球南极区域](https://www.nasa.gov/reference/moonbase-environment/)|低太阳高度、阴影和热环境。|
|R104|[NASA，火星环境](https://science.nasa.gov/mars/facts/)|稀薄大气、尘埃和气候。|
|R105|[NASA，Mars by the Numbers](https://solarsystem.nasa.gov/mars-by-the-numbers/)|火星表面重力近似值。|
|R106|[NASA，毅力号结构与车轮](https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/)|独立驱动、转向、摇臂转向架悬架和轮齿。|
|R107|[JAXA，MINERVA-II1](https://www.hayabusa2.jaxa.jp/en/topics/20180919e/)|小天体弱重力下跳跃移动的实例。|
|R108|[AutoMine](https://automine.cc/)|矿区感知与定位数据，留意非商业限制。|
|R109|[Boreas 多季节驾驶数据](https://arxiv.org/abs/2203.10168)|重复路线、多天气与定位，预印本。|
|R110|[CMU TartanDrive](https://theairlab.org/tartandrive-dataset/)|越野动力学学习及多传感器交互数据。|
|R111|[Barefoot Rover BST110](https://zenodo.org/records/5033623)|地面仪器轮、轮面压力与材料试验。|

## 原型复核与新增对照

|编号|来源|核对内容|
|---|---|---|
|R112|[DART](https://github.com/Lorenzo-Lyons/DART)|缩比试验平台、摩擦与系统辨识脚本，MIT 页面。|
|R113|[CommonRoad Control](https://github.com/CommonRoad/commonroad-control)|控制与模型接口，仓库标明 BSD-3-Clause。|
|R114|[BicycleParameters](https://github.com/moorepants/BicycleParameters)|自行车几何及惯量参数，结合归档许可核对。|
|R115|[Magic Formula Tyre Library](https://github.com/teasit/magic-formula-tyre-library)|GPL-3.0，公开说明已停止维护，仅作能力参照。|
|R116|[Project Chrono 代码](https://github.com/projectchrono/chrono)|BSD-3-Clause 标注及模块说明。|
|R117|[DynamicistToolKit](https://pypi.org/project/DynamicistToolKit/)|自行车基准矩阵及状态空间实现，发行包 0.7.0。|
|R118|[Half Car](https://github.com/nrsyed/half-car)|半车开源对照候选，仓库标注 GPL-3.0。|
|R119|[ApexSim](https://github.com/pzimbrod/apexsim)|赛道和载荷敏感轮胎的对照候选，仓库标注 Apache-2.0。|
|R120|[路面附着估计与 Dugoff 轮胎关系](https://www.mdpi.com/1424-8220/25/7/2234)|联合滑移公式参照。|
|R121|[Stanford 漂移研究的轮胎建模](https://ddl.stanford.edu/sites/g/files/sbiybj25996/files/media/file/marty_avec2018_fullpaper_0.pdf#page=2)|刷子模型分段侧向力参照。|
|R122|[悬架 LPV 方法综述](https://www.mdpi.com/2079-9292/10/17/2120)|悬架阶次与调度工况。|
|R123|[Chalmers Vehicle Dynamics Compendium](https://publications.lib.chalmers.se/records/fulltext/f1ad64e00b09a46c516e11496319a7c0.pdf#page=63)|轮胎松弛长度与瞬态建模参照。|
|R124|[CommonRoad Vehicle Models 3.0.2](https://pypi.org/project/commonroad-vehicle-models/3.0.2/)|固定版本，具体结论以本地 wheel 为准。|
|R125|[CommonRoad Control 0.0.1](https://pypi.org/project/commonroad-control/0.0.1/)|控制和动力学模块的对照归档。|
|R126|[HighwayEnv 运动学源码文档](https://highway-env.farama.org/v1.11/_modules/highway_env/vehicle/kinematics/)|上游运动学约定，版本差异按归档核对。|
|R127|[转向动态辨识研究](https://arxiv.org/abs/2105.04529)|独立执行器建模的参考。|
