# VehPhys 1.3 · Current scope

[Core review](docs/toolkit.md) · [Priority checklist](docs/backlog.csv) · [Model inventory](docs/model_scope.csv) · [Scenario requirements](docs/scenario_scope.csv) · [Chassis tests](chassis.html)

Version 1.3 exposes 34 model IDs through get_model, including the original 23 fixed layouts. New equations cover G05, D08 and W04. A05 supports optional wheel inertia. W05 and T09 have limited component implementations. Controller, learning and world-model experiments are downstream examples. The checklist records remaining limitations. The material below is retained as historical evidence.

---

# 模型证据矩阵

深色方块代表本库状态方程通过运行抽查。空心方块仅表明未进入统一状态推进器，独立部件和外部对照另见逐项审查。M0 为保守登记下限，M2 代表运行，不推断实车有效性。

[审查表](docs/07-decisions.md) · [机器可读卡](reports/cards.json) · [证据](reports/evidence.json)

|模型|运行下限|形式|参考点|状态 / 输入维数|证据来源编号|
|---|---|---|---|---|---|
|G01 Dubins / Reeds–Shepp|□ M0|设计|—|—|R06, R07|
|G02 笛卡尔质点|■ M2|方程|预测点|4 / 2|R01, R113, R32|
|G03 航向质点 / unicycle|■ M2|方程|预测点|4 / 2|R06, R40|
|G04 CV / CA / CTRV / CTRA|■ M2|方程|预测点|6 / 0|R01, R06|
|G05 带附着约束质点 / g-g-v|□ M0|设计|—|—|R05, R119, R47|
|K01 后轴运动学单轨|■ M2|方程|后轴中心|4 / 2|R02, R06, R124|
|K02 质心运动学单轨|■ M2|方程|质心|4 / 2|R02, R03, R126|
|K03 后轴带转角状态单轨|■ M2|方程|后轴中心|5 / 2|R02, R03, R124, R39|
|K04 曲率与加加速度扩展|■ M2|方程|后轴中心|6 / 2|R03, R42|
|K05 双轨 Ackermann 几何|□ M0|设计|—|—|R06, R22|
|K06 前后轴转向单轨|■ M2|方程|质心|6 / 3|R13, R14|
|K07 带一阶响应和纯时延的单轨|□ M0|设计|—|—|R127, R46|
|L01 纵向阻力模型|■ M2|方程|路径纵向|2 / 3|R01, R30|
|L02 单轮制动 / 牵引|■ M2|方程|单轮等效质量|2 / 1|R23, R24|
|L03 动力总成与能量流|□ M0|外接|—|—|R30, R48|
|D01 定速线性单轨|■ M2|方程|质心|2 / 2|R01, R02, R37|
|D02 路径误差线性 / LPV 单轨|■ M2|方程|质心|4 / 3|R02, R09|
|D03 非线性动力学单轨|■ M2|方程|质心|6 / 3|R01, R02, R33, R49|
|D04 速率与侧偏角单轨|■ M2|方程|质心|6 / 3|R37, R55|
|D05 前后轮旋转单轨|■ M2|方程|质心|8 / 3|R124, R23, R51|
|D06 低速稳定离散单轨|□ M0|设计|—|—|R04|
|D07 运动学与动力学混合|□ M0|设计|—|—|R39, R61|
|D08 含侧倾的单轨|□ M0|设计|—|—|R12, R14|
|W01 双轨独立轮力|■ M2|方程|质心|6 / 8|R13, R23|
|W02 双轨四轮旋转|■ M2|方程|质心|10 / 8|R10, R13, R23, R33|
|W03 带侧倾双轨|□ M0|设计|—|—|R12, R13|
|W04 簧上六自由度加四轮转动|□ M0|外接|—|—|R10, R12, R33|
|W05 独驱独转底盘与执行器|□ M0|设计|—|—|R13, R46|
|V01 四分之一车|■ M2|方程|静平衡扰动|4 / 2|R11, R12, R122|
|V02 纵向半车|■ M2|方程|静平衡扰动|8 / 2|R11, R118, R12|
|V03 横向半车|■ M2|方程|静平衡扰动|8 / 2|R11, R12, R122|
|V04 垂向整车|■ M2|方程|静平衡扰动|14 / 4|R11|
|V05 操稳平顺耦合整车|□ M0|设计|—|—|R10, R12|
|V06 路面约束非平面车|□ M0|外接|—|—|R08, R38|
|V07 三维刚体与六分量力|□ M0|设计|—|—|R10, R29|
|V08 LFDM 降阶系列|□ M0|外接|—|—|R34, R35|
|V09 约束多体与柔性多体|□ M0|外接|—|—|R116, R29, R31, R36, R48|
|V10 柔性胎与可变形地面耦合|□ M0|外接|—|—|R23, R28|
|A01 单挂运动学|■ M2|方程|后轴中心|6 / 2|R124, R15, R16|
|A02 多挂与主动挂车转向|□ M0|设计|—|—|R15, R16, R18|
|A03 牵引半挂动力学|□ M0|设计|—|—|R17, R18|
|A04 含侧倾的重型列车|□ M0|设计|—|—|R17, R18|
|A05 多轴刚性卡车 / 客车|□ M0|外接|—|—|R14, R29|
|A06 车架铰接转向工程车|□ M0|设计|—|—|R16, R29|
|B01 三轮车|□ M0|设计|—|—|R13, R22|
|B02 Whipple 自行车|□ M0|部件|—|—|R114, R117, R19|
|B03 摩托车及骑手|□ M0|设计|—|—|R19, R20|
|B04 差速轮式底盘|■ M2|方程|驱动轴中点|3 / 2|R06, R21|
|B05 滑移转向等效瞬心|□ M0|设计|—|—|R21|
|B06 履带及软土动力学|□ M0|外接|—|—|R21, R28, R29|
|T01 线性侧偏刚度|□ M0|部件|—|—|R01, R02, R33|
|T02 摩擦圆 / 椭圆限幅|□ M0|部件|—|—|R23, R24|
|T03 刷子 / Fiala|□ M0|部件|—|—|R121, R23, R25|
|T04 Dugoff|□ M0|部件|—|—|R120, R24|
|T05 简化魔术公式|□ M0|部件|—|—|R23, R33|
|T06 完整系列 MF / PAC|□ M0|外接|—|—|R115, R23, R27|
|T07 TMeasy / TMsimple|□ M0|外接|—|—|R116, R23|
|T08 一阶松弛长度|□ M0|部件|—|—|R123, R23, R27|
|T09 LuGre / 动态刷子|□ M0|设计|—|—|R25, R26|
|T10 刚性环 / 包络接触|□ M0|外接|—|—|R23, R27|
|T11 刚性几何接触 / 柔性有限元胎|□ M0|外接|—|—|R116, R23, R28|
|N01 可辨识物理参数层|□ M0|实验|—|—|R49, R50|
|N02 GP 残差|□ M0|设计|—|—|R52|
|N03 神经轮胎力 / 神经 ODE|□ M0|设计|—|—|R51|
|N04 整车离散残差 / 流映射|□ M0|设计|—|—|R54|
|N05 Koopman / 升维 LPV|□ M0|设计|—|—|R53|
|N06 序列黑箱与概率集成|□ M0|设计|—|—|R49, R54, R58|
|N07 物理自车与条件潜世界|□ M0|设计|—|—|R57, R58|

## 1.0 专项证据

原表保留早期登记下限。23 个已接入布局的 M4 数值对照范围见 [02](docs/stages/02-order.md) 和 [06](docs/stages/06-gate.md)。仅 D01 的实测条件横摆回放按 [07](docs/stages/07.md) 登记 M5，不提升其他模型。

1.1: use the [updated scope classification](docs/model_scope.csv) and [audit](AUDIT.md). Historical status labels do not establish physical accuracy.
