# 06.4　外部工具选型与接口边界

[探测结果](../../reports/interfaces06.json) · [离线转换](../../validation/interfaces06.py) · [测试](../../tests/test_interfaces06.py)

在 V2H_MARL 的 Python 3.10.19 中执行 python -m validation.interfaces06。模块查询未找到 fastsim、carla、traci、libsumo、mujoco、fmpy、rclpy，PATH 查询未发现 sumo、ros2、CarlaUE4。探测仅覆盖当前进程搜索路径。六项均未启动外部实例，不列入联合运行证据。

|工具与依据|建议接入点|需要固定或验证的条件|
|---|---|---|
|[FASTSim](https://natlabrockies.github.io/fastsim/)|轨迹后处理。给定时间、速度、坡度及车辆参数，比较循环能耗|保留目标和可实现车速，先比里程再比能量。禁止将倒车取绝对值混入正向循环。轮端力仍由动力学层计算|
|[CARLA 同步步进](https://carla.readthedocs.io/en/latest/adv_synchrony_timestep/)及[坐标](https://carla.readthedocs.io/en/latest/coordinates/)|第 09 段闭环场景与传感器，单一主时钟推动世界|固定步长不得超过物理子步上限乘子步数。按帧号对齐传感器。外部位姿回放和 CARLA 自车物理只能选一个写入源|
|[SUMO TraCI](https://sumo.dlr.de/docs/TraCI/Vehicle_Value_Retrieval.html)及[FCD](https://sumo.dlr.de/docs/Simulation/Output/FCDOutput.html)|交通流与背景参与者，优先离线 FCD，再评估 TraCI|固定地图投影，前保险杠中心移至质心，导航角转数学角。失效哨兵和车辆传送须断开轨迹，避免虚假加速度|
|[MuJoCo](https://mujoco.readthedocs.io/en/stable/programming/simulation.html)|独立多体约束试验，可复用相同几何的摆锤或轮轴台架|明确 mj_step 控制采样点、摩擦与接触软化参数、质量和惯量。先做落座与能量检查。通用接触不能直接替代土壤本构|
|[FMI 3.0.2](https://fmi-standard.org/docs/3.0.2/)|优先评估 Co-Simulation，通过主控传递时间与动作|记录 FMU 标识、平台、状态恢复能力及返回时间。提前返回时只提交已完成区间，事件与无进展单独处理。拒绝无授权的外部二进制执行|
|[ROS 2 时间设计](https://design.ros2.org/articles/clock_and_time.html)|在线传输和回放。记录仿真时间、接收时间、frame_id 与序列号|使用同一仿真时钟。零时刻未初始化、暂停和回跳均需显式处理。回跳清空历史插值缓存。执行器设超时与失效状态|

第 06 段交付可离线测试的边界。局部道路方向已对齐时 CARLA 令 y 与航向反号，SUMO 令 ψ=(90°−α)π/180°。沿车头方向加上带符号的参考点到质心偏移。仅处理平面同原点坐标，不含地图重投影。速度循环梯形积分的检查样例为 0、1、3 s 对应 0、4、4 m/s，总计 10 m。通信步 [1,2] 在 1.25 提前完成，剩余 0.75 s。此检查不实现 FMI 状态机。

依赖策略为可选进程或离线文件。若接入发行版，须固定版本、运行资源、许可及资产再分发范围，分别验证断连恢复和时间同步。当前优先使用已运行的 CommonRoad、LFDM 和 Chrono，保留以上六项为选型与协议验证。
