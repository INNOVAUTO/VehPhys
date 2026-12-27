# 07.1　实测数据初筛

首个候选为 Kontos、Bódis、Vathy-Fogarassy（2024）[Experimental Sensor Data from Vehicles for Dynamic Vehicle Modeling，第 2 版](https://data.mendeley.com/datasets/x7n6jnjh36/2)，DOI 10.17632/x7n6jnjh36.2。发布页标注 CC BY 4.0。保留作者、版本、许可链接和转换记录。尚未取得文件并验证摘要。

按发布者说明，数据覆盖三辆车、试验场与城市驾驶，采样间隔 0.01 s，提供前轴角度、纵横向加速度、横摆率及四轮轮速。可优先筛选 D01 操稳试次。需检查实际表头、时间戳、角度比例、轴向符号、载荷与胎压分组。不能将轮速均值直接当作制动滑移时的独立真值，也不能假设有扭矩和道路坡度。拟按车辆、试次隔离，再做滤波和训练。路谱、坡道与软地仍需独立来源。

## 实车主候选 ReV-StED

前述 Mendeley 下载请求返回 HTTP 403，未将其计入实测。改用 Abinav Kalyanasundaram、Karthikeyan Chandra Sekaran、Michael Lange、Philipp Stäuber、Wolfgang Utschick 和 Michael Botsch 的 [Real-world Vehicle State Estimation Dataset](https://doi.org/10.5281/zenodo.15270060)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[原始元数据与文件摘要](../../reports/revsted07.json)记录七次采集，合计 531480319 字节。[字段字典来源](https://github.com/MB-Team-THI/UAHL-RevStED)。原始文件只保存在 .local_refs/revsted。

运行 python -B -u -m validation.fetch07，按字节数及发布者 MD5 校验后记录 SHA-256、表头和非空数据行数。只有校验成功才将 .part 改名为 CSV。计划以记录 1–4 作开发、5 作调参、6–7 作冻结留出。拆分之前只允许核对结构、时间质量及实验元数据，若存在重复试次或车辆交叉需重新核查分组再训练。未授权把参考侧偏角作为模型输入。缺失数据不得冒充实测。

已完成七份校验。见[文件摘要](../../reports/revsted07_verified.json)、[标定和留出](07.md)。此处以七个独立文件为分组，未使用 Mendeley 数据。
