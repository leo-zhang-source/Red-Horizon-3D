# P02 主炮低稳布局任务

状态：released；A实图边界决定与B真实28ID只读核对完成，由P发布。
任务ID P02_MAIN_GUN_SEATING；B负责人01a11a48-c1a8-7c22-a651-aa3e545ca499。外层仍blockout，技术局部主炮，不是双炮、全舰装配或精建。

A决定：`outputs/knowledge/blender_workflow/2026-10-08_0051_main_gun_boundary_v08/reports/DECISION.md` SHA `1a1924329ac0f204c373560fa2b634d8770131479667ec976902868cfb432b6f`。恢复v09原低稳贴壳效果，允许候选支承高度与yaw/pitch布局调整，不重复问用户设计许可。
输入候选：`outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19/workfiles/main_support_a1.blend` SHA `dc89c71110b9367c0d0b3674d60e108cf1ebc1c3e9129c8d2a7761f0ecd7693b`。继承其技术修正但不继承视觉通过、旧25姿态结果或checkpoint身份。v06/R3/原P01/设计图与A brief精确绑定见data/inputs.json（原合同来源只读）。输出仅`outputs/art/assets/mantis_lux/2026-10-08_0056_main_gun_seating_v21`。

## 精确修改边界

三接口根（允许局部位置/旋转，保护名称/稳定ID/原scale与层级）：B14.laser.platform、B14.laser.yaw、B14.laser.pitch。platform仍归原laser.mount，yaw仍归platform，pitch仍归yaw。保持原中心舰尾的主炮功能区域；不得把挂点迁移或改船壳。具体实测安装高度与支承方法由B决定并写入技术SPEC，P不代选算法。

允许重建几何/变换的12支承与4腹板：B14.laser.fitted_plinth、B14.laser.foundation、B14.laser.bearing、B14.laser.bearing_inlay、B14.laser.yoke.-1、B14.laser.yoke.1、B14.laser.yoke_trim.-1、B14.laser.yoke_trim.1、B14.laser.trunnion.-1、B14.laser.trunnion.1、B14.laser.axle_cap.-1、B14.laser.axle_cap.1、B15.laser.support.fore_web.-1、B15.laser.support.aft_web.-1、B15.laser.support.fore_web.1、B15.laser.support.aft_web.1。仅这些结构及新B21.laser.support.*可变；新对象必须归三个自有接口根之一，记录真实承力片/非接触自由面/耳轴连接。旧有不再适用的四腹板允许在新候选中替换或移除，完整记录映射，不改历史输入。不得新增假船壳或把支座灌成高楔遮掩距离。

仅允许整体刚体安装配合的9炮体组件：B14.laser.optical_hull、B14.laser.rear_collar、B14.laser.muzzle_armor、B14.laser.focus_bezel、B14.laser.focus_outer、B14.laser.focus_red、B14.laser.recessed_lens、B14.laser.inner_optic、B14.laser.dorsal_cap。局部网格、拓扑、顶点数量、面材料、原修改器及原组件间相对几何严格保护，不能缩炮或削炮。9件必须共享同一刚体变化，保持组内相对变换/距离；仍归pitch。除允许整体刚体变化，不把它们列为可重建几何。原材质节点/参数、世界/灯光/相机不改。

## 接口与验收

原laser.mount、weapon.0.mount、weapon.1.mount世界矩阵相对v06每元素差≤0.00001m/等值矩阵公差；三接口roots以外所有非本任务对象存在、求值几何、世界变换、父子、材质与可见性保持输入一致。原壳/补壳/20RCS/入口/内部禁止改；22恢复仍由表面B负责，本模块只读完整v06壳测量，不重复装入源22。所有原材质保留，包括未使用材质；保留引用只加于获派支承未用槽，不改变材质自身与面赋值。

中性主炮发射方向与原候选相同（世界-Y）；yaw±25°、elev0–20°目标保持。新布局重新测至少5×5=25姿态及明确风险中间角，不能沿用旧通过；自身U架/炮身与外部邻居分别验，合法耳轴接合写明对象对及区域，不能整件豁免。三角面交叉有限样本不等于连续扫掠/实体包含已通过，报告边界。输出新静态包络、采样动作包络与实际接口给表面/唯一装配B，由C复测后冻结。

每片真实承力面全域边界与面内取样，绝对接触间隙≤0.02m，无新增侵入；无壳区域明确标非承力，不填虚假命中。连接须显示承力截面/连续腹板/底座与回转结构关系；不能只有最小点或碰撞相交数。实体求值零新增非流形/退化，预算仍3600对象/400000求值三角；尺度/坐标、读回与依赖完整。

视觉标准：回转座贴近真实甲板，低稳且自然接壳，U架承托厚切角炮体；不再读成高楔台或细腿撑盘。保留深层光学口与两轴识别，不能以环厚薄替代整体低稳判断。与v09图02及a0失败图对照同机位front/side/rear、极限、接口剖面及整舰。保留原灯材，不隐藏邻件或裁图避开风险；剖视须明确切平面且配完整图。C设计/结构/整体接口分别检查，数值不覆盖视觉。

## 交付、历史与边界

B写实施脚本/技术任务，P串行登记，全部Blender走journal；A/P不代模型操作。写新候选，保留v19原脚本/失败/检查/图。源a1技术结论待B固定，不冒充用户通过。历史v14三次视觉修正、v19方法a0视觉失败及a1技术修正次数逐项继承；本次是A明确接口边界调整后的不同局部方法，记录单独尝试链且每方法首次失败后最多三轮修正，不抹历史。

B自检固定后交C独立重开/量测/多视角复验，C意见回P，设计边界分歧交A。本次覆盖WEAP-C01和C03主炮，双炮WEAP-C02与全模块/装配/用户粗模审阅仍待。输出可编辑隔离模型、输入/脚本/参数SHA、全量非目标/刚体几何检查、承力/碰撞/接口数据、同机位图、状态与失败历史；reference-only上下文从以后装配交付排除。

发布前输入核对：B19 a1作者13项技术检查通过，固定候选SHA不变；a1未渲染，a0同布局视觉失败继续有效。检查证据 `outputs/art/assets/mantis_lux/2026-10-08_0012_weapon_support_sample_v19/data/check_a1_detail.json` SHA `15a4dc1841e0c0b017b4628e07d4ffe85989e7a4f8b4b5b45cbf27066bd490f0`。B真实回传确认28ID/9炮体parent=pitch及原层级/scale可保留；B建议仅作为技术候选，具体新值由B实测、自检、C复验，不是A批准数值。
