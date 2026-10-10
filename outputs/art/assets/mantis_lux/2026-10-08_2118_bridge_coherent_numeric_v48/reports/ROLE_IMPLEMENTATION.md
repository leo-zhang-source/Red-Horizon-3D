# 15角色与独立检查代码索引

所有表由Evidence统一附原输入path/SHA/根JSON Pointer、稳定记录ID及derived_from。根指针保留全文件，行内original_surface_id/side/index/reference_id定位具体原记录；不把新G字段伪装原值。语义字段的具体wire别名见schema.json。

|角色|实现及完整域依据|
|---|---|
|original_bridge_lower / upper|check_coherent.original_references：每原U→P→实际面，逐片闭三角完整分片、XYZ差及无叠并集|
|completion_bridge_lower / upper|completions：每Q正域及边界资格账本、W/W+3到同一K；Q为空明确不适用|
|side_lower_curve / side_upper_curve|side_roles：18原段独立闭区间、两端双Z、实际共享链、全XYZ界|
|bridge_vertical_band|side_roles：原C(s)+3v、同一实际上下链完整(s,v)分片；原D/L邻接分支|
|original_plate_lower / upper|R.mapping及nonbridge_roles：全部旧声明有效域、缺口原规则、L接口原字段另核；Checker.reference_completeness|
|plate_exterior_vertical|原轮廓侧面参数图、完整上下环与全点误差，外壳3D/拓扑|
|internal_bridge_plate|side_roles及internal_volume：整竖帶正域、原板/桥参考、实际存储基础、无重叠内壁与同体体积|
|foot_sole|全foot polygon实际面映射及完整源H支持0..0.02，非只足中心|
|foot_upper_attachment|R.internal_mapping与nonbridge_roles：整域实际边界节点虚拟三角、完整参考/误差/体积|
|foot_wall|原sole+.245完整环侧图，actual共享环、全部3D和误差|
|plate_foot_attachment|attachment映射/完整面积、实际切口/足环共享边、internal_volume整域入体|

上/下固定关系由thickness/paired_faces另作共同全域细分，K_sim实际残差单列。所有错误界调用同一个R.bound：Egeom≤1/50000m、E64+E32≤1/12500m、总≤1/10000m；新角色没有新额度。内域证书使用实际存储basis和非负重心权重；Eeval未测null。

成功所需阶段在worker.STAGES完整列出；numeric_result必须列completed/unperformed和各表SHA。任何一个角色缺失、缺表、全域失败、容量停止都不能输出全部通过。
