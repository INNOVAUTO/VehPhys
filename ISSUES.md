# 开放问题

- W02 的轮速稳定性保护是局部估算，需覆盖低速和事件边界。
- VDSim 再分发依据不足，仅限可选本地对照。
- 已核实 ReV-StED 许可与输入语义。仅有 D01 条件回放 M5 证据，缺独立整车参数、跨车型与实测路谱验证。
- 特殊地形缺介质参数，禁止将重力缩放等同于行星场地验证。

已解决 02.4。旧 spatial.log 在 torch.linalg.cholesky 处记录 Windows 访问冲突。改用三阶 LDLᵀ 后，单线程专项与两次整套回归均无此异常。原环境底层原因尚未确定。

已解决 02.6。四分之一车的独立参照缩放错误已修复，保留原日志并新增两项尺度回归。见 [实验账本](VALIDATION.md)。

04 的扫掠显示采样矩形，未含额外机具和连续碰撞判据。极地履带滑移为输入而非预测量，摇臂车单侧连杆未耦合地形接触。05 和 06 需继续处理。

05 未闭合物理项详见 docs/stages/05-coverage.md。湿度为插值，冰雪为代理，车辙为给定压力计算，缺动态轮荷到土压力、形变地形回馈、重复压密和推雪阻力。06 评估独立土槽接口。

## 06.3 外部联算已运行，原始静载异常已定位

[候选](reports/chrono_candidates.json) 中的 PyChrono 9.0.0 win-64 py310_4852 已下载校验 (local archive)，490056331 字节，SHA-256 为 45364ca979a53072914445b8cabdfa085757e6ca82dbb79ed9875ffed2d5a375。已通过私有 Irrlicht、SDL2 预加载解决导入问题。[刚性与 SCM 联算](docs/stages/06-chrono.md) 已运行，静载偏差 0.338% 超门槛，动态冲量闭合。LFDM 侧倾和动态载荷转移仍未独立联算。

06.6 [六组落座诊断](docs/stages/06-chrono.md)排除了单靠断开传动、制动或减半步长即可消除偏差的推测。NSC 均值偏差 0.014%，仍有较大波动，未认定静态平衡。

06.6 [固定地面敏感性](docs/stages/06-gate.md)显示，固定约束下声明质量仍影响 SMC 阻尼。默认地块保留失败标记，230400 kg 假设下两个步长通过整车平均静载。自由圆柱仍波动，SCM 压入的两轮空间加密误差未单调下降，不能宣称收敛或实车有效。

09 边界初态 1.95 m、0.13 rad 导致越界，见 reports/driving09.json。10 矿卡热模型为集中假设。11 三维是斜投影，悬架单向驱动。12 独立虚拟环境复用依赖，跨平台 CI 未执行。所有限制见 docs/stages/12.md。

1.1: see [audit](AUDIT.md) for unsupported models, untested domains and failed examples. Lunar rigid-deck support fails. Braking improves 48 of 102 test windows. Do not generalize from measured passenger-vehicle tests.
