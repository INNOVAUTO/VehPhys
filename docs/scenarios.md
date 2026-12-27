# 场景与车辆模型选型表

[返回总览](../README.md) · [场景接口与物理依据](06-environments.md) · [验证计划](03-validation.md) · [机器可读需求](../scenarios.json) · [来源](05-sources.md)

每行定义一项实验。相同场地可以关联多行，包括不同材料、任务和传感器条件。先看希望得到的量，再确定要增加哪些部件。表中的模型编号见[原模型目录](catalog.md)。**候选模型只是起点，单独运行通常不够。** 测试编号 E01–E16 指向场景验证计划。特征是输入、待标定量或观测需求，所列来源提供物理依据或相近场景实例，不代表已经采到这些量。

## 铺装道路

|场景与任务|关键特征|候选与所需能力|建议对照|依据|
|---|---|---|---|---|
|P01 干燥平直沥青或水泥混凝土 · 前滚转向与均匀附着饱和|车速、路面纹理、轮胎温压、实测等效附着|D03 / W02 · 平路前滚，附着合力边界|E01 · 固定轮胎换路面，比较横摆与轴力利用率|[R85](https://infotechnology.fhwa.dot.gov/circular-texture-meter/) [R80](https://publikationen.bibliothek.kit.edu/1000192628)|
|P02 湿路、标线、井盖与修补带 · 左右轮跨低附着带制动|轮迹、补丁边界、逐轮附着、轮速|W02 · 平路前滚，附着合力边界，逐轮接触采样，轮速动力学|E02 · 相同轮端扭矩左右镜像，偏航增量反号|[R85](https://infotechnology.fhwa.dot.gov/circular-texture-meter/) [R86](https://highways.fhwa.dot.gov/safety/speed-management/guidelines-use-variable-speed-limit-systems-wet-weather/chapter-2-driver)|
|P03 暴雨、车辙积水与排水不良 · 水滑导致接触力衰减|水膜深度、胎纹、胎压、轮速、排水条件|W02 / V05 · 逐轮接触采样，水膜承载与失接触|E03 · 扫水深与速度，对照实测接地力和失效区|[R86](https://highways.fhwa.dot.gov/safety/speed-management/guidelines-use-variable-speed-limit-systems-wet-weather/chapter-2-driver)|
|P04 山路、匝道与高速坡顶 · 曲率和横坡耦合|道路法向、坡度、超高、曲率、速度|V06 / V05 · 三维路面切向及法向，动态轮荷|E04 · 同半径反向横坡比较法向力和侧向需求|[R08](https://arxiv.org/abs/2204.09720) [R72](https://www.asam.net/standards/detail/opendrive/)|
|P05 桥接缝、坑洼、石块铺面和减速带 · 跨障与轮跳|双轮迹高程、相干性、接触包络、悬架参数|V04 / V05 · 空间路面高程，簧上与簧下响应|E05 · 固定空间波长改变速度，比较轮荷与车身频谱|[R73](https://www.asam.net/standards/detail/opencrg/) [R87](https://www.iso.org/standard/71202.html) [R11](https://www.mdpi.com/2073-8994/13/12/2442)|
|P06 桥面横风或隧道出口 · 阵风对高侧面积车的影响|风矢量、车速、气动中心、遮挡边界|W03 / V05 · 车体相对风载与力矩，车身侧倾|E06 · 反转侧风，比较横摆与侧倾增量|[R36](https://github.com/TUMFTM/Open-Car-Dynamics) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|
|P07 透水沥青、刻槽混凝土与抛光车辙 · 纹理和排水对湿路力曲线的影响|纹理指标、渗排水、磨耗、轮迹与胎纹|W02 · 湿路随速和纹理标定，逐轮接触采样|E03 · 分车速与磨耗测湿干差，不自动推断水滑|[R85](https://infotechnology.fhwa.dot.gov/circular-texture-meter/) [R86](https://highways.fhwa.dot.gov/safety/speed-management/guidelines-use-variable-speed-limit-systems-wet-weather/chapter-2-driver)|

## 港口与重载场站

|场景与任务|关键特征|候选与所需能力|建议对照|依据|
|---|---|---|---|---|
|H01 平整堆场牵引车单车低速对位 · 前后切换的几何可达性|后轴轨迹、等效轮角、车体外廓、目标位姿|K03 · 平面位姿与轨迹，有符号倒车|E07 · 仅评估无挂车单车的末端位姿和扫掠路径|[R89](https://www2.apmterminals.com/en/maasvlakte/about/our-terminal) [R06](https://www.lavalle.pl/planning/ch13.pdf#page=7)|
|H02 集装箱码头重载转弯和制动 · 装卸后转向稳定与轮荷|箱重与偏置、轮距、双胎、转向模式、铺面接缝|V05 / A05 / W03 · 载重、惯量和质心变化，车身侧倾，动态轮荷，逐轮接触采样|E08 · 同轨迹空载与偏载对照，比较轮荷下界和侧倾|[R88](https://www.pianc.org/publication/design-and-maintenance-of-container-terminal-pavements/) [R13](https://www.mdpi.com/2076-0825/10/8/184)|
|H03 固定轮迹、联锁块铺面与轨槽 · 反复通行后路面变化|累计轴载、接缝高差、结构挠度、轮迹重叠|V05 / V09 · 累计载荷与铺面演变，空间路面高程，簧上与簧下响应|E05 E08 · 养护前后同测线对照冲击和永久变形|[R88](https://www.pianc.org/publication/design-and-maintenance-of-container-terminal-pavements/) [R87](https://www.iso.org/standard/71202.html)|
|H04 港区牵引车带半挂倒靠 · 挂车扫掠和折叠风险|铰点偏置、挂车轴距、轮角延迟、箱体外廓|A01 / A02 · 铰接几何或关节，有符号倒车，平面位姿与轨迹|E07 · 对位误差、最大铰角和尾部扫掠包络|[R15](https://arxiv.org/abs/1605.04393) [R16](https://arxiv.org/abs/1912.06264) [R89](https://www2.apmterminals.com/en/maasvlakte/about/our-terminal)|
|H05 自动化码头多轮转向运输车 · 低速横移、对位及装卸区交互|转向拓扑、轮角同步、定位盲区、停靠窗口|K06 / W05 / A05 · 多轮转向与执行器，传感失效与时间戳，平面位姿与轨迹|E07 E11 · 单轮角滞后对蟹行误差与轮胎擦滑的影响|[R13](https://www.mdpi.com/2076-0825/10/8/184) [R89](https://www2.apmterminals.com/en/maasvlakte/about/our-terminal)|

## 矿山

|场景与任务|关键特征|候选与所需能力|建议对照|依据|
|---|---|---|---|---|
|M01 露天矿重载持续下坡 · 缓速器、再生和机械制动分配|坡度序列、载重、挡位、热容量、制动功率图|L01 / L03 / A05 · 纵坡重力分量，载重、惯量和质心变化，制动功率与热状态|E09 · 对照空重载的势能差、制动能量与温升|[R90](https://stacks.cdc.gov/view/cdc/8915/cdc_8915_DS1.pdf?download-document-submit=Download#page=5) [R30](https://www.nlr.gov/transportation/fastsim)|
|M02 露天矿碎石搓板路与车辙 · 滚阻和悬架冲击|不平度、压实度、挠度、载荷与车速|V05 / A05 · 空间路面高程，簧上与簧下响应，分路面滚阻|E05 E09 · 分离坡阻和滚阻，比较能耗及轮荷波动|[R91](https://www.tandfonline.com/doi/abs/10.1080/14488353.2018.1443376) [R87](https://www.iso.org/standard/71202.html)|
|M03 洒水或雨后矿区便道 · 松软表层反复碾压|含水率、层厚、剪切位移、土基强度与车辙|V10 / B06 · 轮土或履带土壤接触，地形状态可写与复驶|E10 · 复驶与新土并列，测沉陷、滑转、净牵引|[R28](https://api.projectchrono.org/vehicle_terrain.html) [R91](https://www.tandfonline.com/doi/abs/10.1080/14488353.2018.1443376) [R99](https://elib.dlr.de/97357/1/__rm-samba01_userdir_project_RST_Dokumente_Unsere%20Paper_ECCOMAS_2015_paper_Full_Paper_Lichtenheldt_Hellerer.pdf#page=4)|
|M04 地下矿巷与铰接装载机 · 无卫星定位下的弯道通过|巷道几何、障碍、铰角、里程计漂移、定位延迟|A06 · 铰接几何或关节，传感失效与时间戳|E11 · 同开环动作关闭定位，分查真值与估计误差|[R92](https://stacks.cdc.gov/view/cdc/222528) [R108](https://automine.cc/)|
|M05 露天矿回头弯与卸载台边缘 · 高质心车辆的横坡转向|横坡、纵坡、折线坡顶、边界、质心与载荷偏移|V05 / A05 · 三维路面切向及法向，车身侧倾，载重、惯量和质心变化，动态轮荷|E04 E08 · 同弯道空重载对照内侧轮荷与侧倾，独立标记边缘|[R90](https://stacks.cdc.gov/view/cdc/8915/cdc_8915_DS1.pdf?download-document-submit=Download#page=5) [R12](https://www.mdpi.com/1996-1073/14/9/2378)|

## 极地与冻融

|场景与任务|关键特征|候选与所需能力|建议对照|依据|
|---|---|---|---|---|
|I01 黑冰、无水膜冰面与压实雪路 · 冰雪界面附着变化|表面温度、液态水、粗糙度、滑速、胎面|W02 / V05 · 冰雪界面温度及滑速模型，逐轮接触采样|E12 · 温度和滑速分组留出，比较滑移力曲线|[R93](https://www.sciopen.com/article/10.1007/s40544-022-0715-5?issn=2223-7690) [R94](https://erdc-library.erdc.dren.mil/bitstream/11681/9109/1/CRREL-90-9.pdf#page=32)|
|I02 深雪、风积雪和雪地履带 · 压雪、推雪与托底|雪层厚度、密度、硬度、底层与离地间隙|B06 / V10 · 雪层压实与推雪阻力，地形状态可写与复驶|E10 E12 · 新雪与复驶比较雪槽、牵引及托底事件|[R94](https://erdc-library.erdc.dren.mil/bitstream/11681/9109/1/CRREL-90-9.pdf#page=32)|
|I03 南极牵引车与雪橇列车 · 寒区牵引需求和续航|雪温、雪强度、橇重、牵引点、动力限值|B06 / L03 · 雪层压实与推雪阻力，拖曳与雪橇阻力，低温功率与能量边界|E12 · 同路线改橇载，对照牵引力与单位里程能耗|[R95](https://erdc-library.erdc.dren.mil/bitstreams/34e52882-ef72-4190-808b-7c330a9fc9e8/download#page=6) [R98](https://www.energy.gov/articles/winterizing-your-electric-vehicle)|
|I04 冻土路基与融沉带 · 季节几何改变和基层软化|冻融阶段、沉降图、含水率、承载测试|V05 / V10 · 空间路面高程，冻融地基与季节几何|E05 E10 · 固定里程定位比较季节高程与轮荷|[R97](https://nsidc.org/learn/parts-cryosphere/frozen-ground-permafrost/science-frozen-ground)|
|I05 湖河或海面浮冰冰路 · 冰盖承载与移动荷载的耦合边界|冰况勘测、裂隙、边界、外部冰盖评估结果|V09 · 独立冰盖结构与水体评估|E13 · 无专业评估仅报未知，禁止给出放行结论|[R96](https://www.inf.gov.nt.ca/sites/inf/files/resources/0016-001_norex_ice_road_constr._web.pdf#page=35)|
|I06 吹雪、白化与极夜作业 · 低对比度下的定位和控制退化|照明、能见度、风速、积雪漂移、观测延迟|K03 / W02 · 光照与阴影，传感失效与时间戳|E11 · 同一雪地真值轨迹回放，对照估计漂移与失效时刻|[R94](https://erdc-library.erdc.dren.mil/bitstream/11681/9109/1/CRREL-90-9.pdf#page=32) [R109](https://arxiv.org/abs/2203.10168)|

## 其他自然地面

|场景与任务|关键特征|候选与所需能力|建议对照|依据|
|---|---|---|---|---|
|F01 沙丘、松砂与砾石过渡 · 爬坡牵引与沉陷|粒径、密度、坡角、轮齿、接地压强|V10 / B06 · 轮土或履带土壤接触，纵坡重力分量，地形状态可写与复驶|E10 · 相同坡度改变初始密度，比较牵引和车辙|[R28](https://api.projectchrono.org/vehicle_terrain.html) [R99](https://elib.dlr.de/97357/1/__rm-samba01_userdir_project_RST_Dokumente_Unsere%20Paper_ECCOMAS_2015_paper_Full_Paper_Lichtenheldt_Hellerer.pdf#page=4)|
|F02 林地、农田、草皮和泥泞双层土 · 湿软表层剪切与硬底接触|分层强度、含水率、根系或覆盖层、车辙深度|V10 / B06 · 轮土或履带土壤接触，分层材料与穿透，地形状态可写与复驶|E10 · 按地块和天气留出，测重复通行差异|[R28](https://api.projectchrono.org/vehicle_terrain.html) [R110](https://theairlab.org/tartandrive-dataset/)|
|F03 裸岩、台阶与块石路 · 多点接触、托底和离地|三维网格、轮廓、轮径、悬架行程、底盘间隙|V09 / V10 · 三维障碍与底盘几何，接触建立、丢失与重置|E14 · 正反越障比较接触序列与最小离地间隙|[R23](https://api.projectchrono.org/wheeled_tire.html) [R29](https://api.projectchrono.org/vehicle_models.html)|

## 地外表面

|场景与任务|关键特征|候选与所需能力|建议对照|依据|
|---|---|---|---|---|
|X01 月面松散月壤与坡地 · 低重力轮土牵引|局部重力、轮齿、土壤密度、剪切和压沉参数|V10 · 重力驱动车体和介质，轮土或履带土壤接触，地形状态可写与复驶|E10 E15 · 同轮载不同重力试验分组，检查牵引与沉陷|[R99](https://elib.dlr.de/97357/1/__rm-samba01_userdir_project_RST_Dokumente_Unsere%20Paper_ECCOMAS_2015_paper_Full_Paper_Lichtenheldt_Hellerer.pdf#page=4) [R100](https://spectrum.library.concordia.ca/id/eprint/985320/) [R101](https://science.nasa.gov/moon/facts/) [R102](https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html)|
|X02 月球南极长阴影与温差 · 光照、热状态和自主导航|地形遮挡、太阳方向、表面温度、能源和观测质量|V09 / L03 · 重力驱动车体和介质，光照与阴影，传感失效与时间戳，热环境与热状态|E11 E15 · 固定力学状态改变光照，先测观测再测闭环能耗|[R101](https://science.nasa.gov/moon/facts/) [R103](https://www.nasa.gov/reference/moonbase-environment/)|
|X03 火星沙地、薄壳与陷车 · 分层轮土作用和滑移估计|重力、颗粒层、壳厚、轮速、地速、尘埃|V10 · 重力驱动车体和介质，轮土或履带土壤接触，分层材料与穿透，地形状态可写与复驶|E10 E15 · 地面模拟物与低重力试验隔离，查滑移与牵引|[R100](https://spectrum.library.concordia.ca/id/eprint/985320/) [R104](https://science.nasa.gov/mars/facts/) [R105](https://solarsystem.nasa.gov/mars-by-the-numbers/) [R111](https://zenodo.org/records/5033623)|
|X04 火星岩块与沟坎 · 六轮摇臂转向架过障|障碍网格、摇臂几何、差动约束、独立轮矩|V09 · 重力驱动车体和介质，摇臂转向架约束，三维障碍与底盘几何，接触建立、丢失与重置|E14 E15 · 比较轮荷分配、姿态、刮底及接触重建|[R105](https://solarsystem.nasa.gov/mars-by-the-numbers/) [R106](https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/)|
|X05 小天体弱重力表面 · 弹跳、短时飞行与再接触|局部引力场、自转、冲量、形状与恢复参数|V07 / V09 · 空间变化的引力与自转，弹道与冲击动力学，接触建立、丢失与重置|E16 · 离地时零接触力，核对飞行与再接触事件|[R107](https://www.hayabusa2.jaxa.jp/en/topics/20180919e/) [R60](https://arxiv.org/abs/2207.05060)|
