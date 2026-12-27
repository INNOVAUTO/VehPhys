# 05 场景需求与代码证据

表中已测表示独立模块在合成输入下通过检查。局部表示原要求只覆盖一部分。缺失表示暂无对应实现证据。即使没有列出缺口也未必已经联算，真实场景仍须另行验收。

|编号|任务|要求数|局部或缺失能力|
|---|---|---:|---|
|P01|干燥平直沥青或水泥混凝土|2|模块齐备，需任务验收|
|P02|湿路、标线、井盖与修补带|4|模块齐备，需任务验收|
|P03|暴雨、车辙积水与排水不良|2|water_film|
|P04|山路、匝道与高速坡顶|2|road_3d|
|P05|桥接缝、坑洼、石块铺面和减速带|2|模块齐备，需任务验收|
|P06|桥面横风或隧道出口|2|body_wind|
|P07|透水沥青、刻槽混凝土与抛光车辙|2|wet_law|
|H01|平整堆场牵引车单车低速对位|2|模块齐备，需任务验收|
|H02|集装箱码头重载转弯和制动|4|payload|
|H03|固定轮迹、联锁块铺面与轨槽|3|pavement_history|
|H04|港区牵引车带半挂倒靠|3|模块齐备，需任务验收|
|H05|自动化码头多轮转向运输车|3|multi_steer, sensor_mask|
|M01|露天矿重载持续下坡|3|payload|
|M02|露天矿碎石搓板路与车辙|3|rolling_map|
|M03|洒水或雨后矿区便道|2|soil|
|M04|地下矿巷与铰接装载机|2|sensor_mask|
|M05|露天矿回头弯与卸载台边缘|4|road_3d, payload|
|I01|黑冰、无水膜冰面与压实雪路|2|ice_law|
|I02|深雪、风积雪和雪地履带|2|snow|
|I03|南极牵引车与雪橇列车|3|snow, tow, cold_power|
|I04|冻土路基与融沉带|2|seasonal_ground|
|I05|湖河或海面浮冰冰路|1|ice_structure|
|I06|吹雪、白化与极夜作业|2|lighting, sensor_mask|
|F01|沙丘、松砂与砾石过渡|3|soil|
|F02|林地、农田、草皮和泥泞双层土|3|soil, layers|
|F03|裸岩、台阶与块石路|2|mesh, contact_events|
|X01|月面松散月壤与坡地|3|variable_g, soil|
|X02|月球南极长阴影与温差|4|variable_g, lighting, sensor_mask, thermal|
|X03|火星沙地、薄壳与陷车|4|variable_g, soil, layers|
|X04|火星岩块与沟坎|4|variable_g, rocker_bogie, mesh, contact_events|
|X05|小天体弱重力表面|3|gravity_field, flight, contact_events|

|能力|含义|模块|检查|边界|
|---|---|---|---|---|
|flat|平路前滚|[equations.rhs](../../vehphys/equations.py)|[flat_wheel_speed](../../tests/test_road.py)|模块已测|
|force_limit|附着合力边界|[equations.project](../../vehphys/equations.py)|[braking_limit_and_guarded_failure](../../tests/test_models.py)|模块已测|
|per_wheel|逐轮接触采样|[terrain.road_rhs](../../vehphys/terrain.py)|[resample_and_reject](../../tests/test_road.py)|模块已测|
|spin|轮速动力学|[equations.rhs](../../vehphys/equations.py)|[flat_wheel_speed](../../tests/test_road.py)|模块已测|
|water_film|水膜承载与失接触|—|—|缺失|
|road_3d|三维路面切向及法向|[surface.road_frame](../../vehphys/surface.py)|[surface](../../tests/test_stage02.py)|局部标架，缺完整曲面动力|
|normal_load|动态轮荷|[coupled.advance](../../vehphys/coupled.py)|[static_and_hole](../../tests/test_coupled.py)|模块已测|
|profile|空间路面高程|[terrain.Road](../../vehphys/terrain.py)|[plane_gravity](../../tests/test_road.py)|模块已测|
|suspension|簧上与簧下响应|[coupled.advance](../../vehphys/coupled.py)|[gradient](../../tests/test_coupled.py)|模块已测|
|body_wind|车体相对风载与力矩|—|—|缺失|
|roll|车身侧倾|[coupled.advance](../../vehphys/coupled.py)|[left_right_and_pitch](../../tests/test_coupled.py)|模块已测|
|wet_law|湿路随速和纹理标定|[terrain.Road](../../vehphys/terrain.py)|[resample_and_reject](../../tests/test_road.py)|仅插值，未标定速度与纹理|
|pose|平面位姿与轨迹|[equations.rhs](../../vehphys/equations.py)|[kinematic_symmetries](../../tests/test_models.py)|模块已测|
|reverse|有符号倒车|[equations.rhs](../../vehphys/equations.py)|[reverse](../../tests/test_stage02.py)|模块已测|
|payload|载重、惯量和质心变化|[loading.static_loads](../../vehphys/loading.py)|[tandem_payload](../../tests/test_loading.py)|仅静载，缺惯量更新|
|pavement_history|累计载荷与铺面演变|—|—|缺失|
|articulation|铰接几何或关节|[articulated.chain](../../vehphys/articulated.py)|[chain_reduction_and_no_slip](../../tests/test_chain.py)|模块已测|
|multi_steer|多轮转向与执行器|[special.wheel_commands](../../vehphys/special.py)|[no_slip](../../tests/test_special.py)|未接执行器|
|sensor_mask|传感失效与时间戳|—|—|缺失|
|grade|纵坡重力分量|[terrain.road_rhs](../../vehphys/terrain.py)|[plane_gravity](../../tests/test_road.py)|模块已测|
|brake_heat|制动功率与热状态|[actuators.update](../../vehphys/actuators.py)|[heat_balance_fade](../../tests/test_actuators.py)|模块已测|
|rolling_map|分路面滚阻|—|—|缺失|
|soil|轮土或履带土壤接触|[soil.deform](../../vehphys/soil.py)|[pressure_inverse_and_shear](../../tests/test_soil.py)|给定压力，未联算牵引|
|history|地形状态可写与复驶|[soil.deform](../../vehphys/soil.py)|[reload_isolation_and_rollback](../../tests/test_soil.py)|模块已测|
|ice_law|冰雪界面温度及滑速模型|[soil.climate](../../vehphys/soil.py)|[climate](../../tests/test_soil.py)|温度滑速代理，未标定|
|snow|雪层压实与推雪阻力|[soil.climate](../../vehphys/soil.py)|[climate](../../tests/test_soil.py)|仅摩擦混合，缺推雪与雪层压实|
|tow|拖曳与雪橇阻力|—|—|缺失|
|cold_power|低温功率与能量边界|—|—|缺失|
|seasonal_ground|冻融地基与季节几何|[soil.climate](../../vehphys/soil.py)|[climate](../../tests/test_soil.py)|给定温度沉降，缺热传导|
|ice_structure|独立冰盖结构与水体评估|—|—|缺失|
|lighting|光照与阴影|—|—|缺失|
|layers|分层材料与穿透|—|—|缺失|
|mesh|三维障碍与底盘几何|—|—|缺失|
|contact_events|接触建立、丢失与重置|[coupled.advance](../../vehphys/coupled.py)|[static_and_hole](../../tests/test_coupled.py)|离地裁剪，缺冲击重置|
|variable_g|重力驱动车体和介质|[soil.deform](../../vehphys/soil.py)|[mirror_gravity_and_gradient](../../tests/test_soil.py)|分开检查车身与压力，缺材料随重力变化|
|thermal|热环境与热状态|—|—|缺失|
|rocker_bogie|摇臂转向架约束|[special.rocker_side](../../vehphys/special.py)|[terrain_surrogates](../../tests/test_special.py)|单侧平面闭合|
|gravity_field|空间变化的引力与自转|—|—|缺失|
|flight|弹道与冲击动力学|—|—|缺失|
