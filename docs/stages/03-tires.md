# 03　轮胎模型与力的方向

## 原始依据与接口选择

[Chrono 轮胎说明](https://api.projectchrono.org/wheeled_tire.html)和[逐文件原始清单](../../third_party/snapshots/manifest.json)配套使用。按文件内函数和选项核对，网页版本差异需记录。当前只有简化模型进入本库，三个 C++ 文件用于阅读和后续原生对照。

|族|复核重点|本库处理|
|---|---|---|
|Brush|接地印迹内先黏着再滑动，压力分布决定饱和曲线|下文独立积分校验，未标定胎面|
|Fiala|ChFialaTire.cpp 的 FialaPatchForces 同时接收 κ、α 和法向力并给出回正力矩|T03 只提供纯侧偏，当前叠加纵向力后的圆限幅与完整联合力模型有差异|
|Dugoff|[原始研究](https://saemobilus.sae.org/papers/analysis-tire-traction-properties-influence-vehicle-dynamic-performance-700377)考虑纵横向耦合。具体实现见 [components.py](../../vehphys/components.py)|本地简化版取需求 q=(Cxκ,−Cy tanα)/(1+κ)，λ=min(1,μFz/(2‖q‖))，返回 λ(2−λ)q。仅对前进、κ>−1 使用。分母约定和锁死边界须与数据逐项核实|
|Magic Formula|ChPac02Tire.cpp 的 CalcFxyMz 包含载荷、外倾与力矩，联合模式需要独立系数|T05 以 BCD=Cα 固定原点刚度，用纯侧偏四参数曲线。完整 PAC02 仍为外接任务|
|TMeasy|ChTMeasyTire.cpp 的 tmxy_combined 依赖初始斜率、峰值和滑动支，低速另有 CombinedCoulombForces|先锁定指定版本与同一轮胎参数，再做原生曲线对照。不能以纯侧偏拟合取代低速接地|

## 联合刷子力的独立推导

取轮系沿前滚方向的地面速度 U>0，κ=(Rω−U)/U，tanα=V/U，q=(Cxκ,−Cy tanα)，D=‖q‖，C=μFz。将归一化接地长度 s 从前缘 0 积至后缘 1。假设弹性剪切需求密度 2sD，抛物线摩擦上限 6Cs(1−s)。前者在纯黏着时积分得 D，后者全滑动时积分得 C。两曲线交于 s*=1−D/(3C)。积分较小者得到

    t=min(D/(3C),1)
    F=(q/D) C t (3−3t+t²)

C=0 或 D=0 时力为零。纯侧偏下恢复 T03 公式。轮胎接地功率 U(−Fxκ+Fy tanα) 非正。这里假设各方向摩擦上限相同、接地横向均匀、无外倾、无回正力矩，未包含胎面记忆或静摩擦。联合刷子会在完全饱和前就降低合力，与直接投影至摩擦圆的 T02 有不同过渡区。

[独立积分脚本](../../validation/brush_reference.py)逐点比较上述闭式和 4096 点中点积分。运行 python -m validation.brush_reference。仅在声明的合成网格中检查总力绝对误差小于 0.001 N、耗散方向与上限。下一步还需和可微实现做零点、切换附近、低速与松弛状态对照。

[100 点结果](../../reports/brush_reference.json)中，闭式与积分最大差 0.000190735 N。此为算法一致性检验，未使用实测轮胎数据。
