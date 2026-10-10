# ARES-07 机械臂骨架、动画与 Godot 接入计划（v09）

日期：2026-09-08  
本轮范围：只制作机械臂，不制作火花、烟雾、飞机运动、挡轮器或电缆动画。  
执行原则：每个大任务验收通过后才能进入下一个；所有新成果进入独立 v09 批次，不覆盖 v08。

## 一、现状依据

本计划基于以下实际文件，而不是只根据口头描述制定：

- Blender 主文件：`outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend`
- v08 报告：`outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/reports/mechanical_articulation_v08.md`
- Godot 工程：`godot_project/project.godot`
- Godot 当前场景：`godot_project/main.tscn`
- Godot 当前静态资源：`godot_project/assets/Red_Horizon_ARES07_Aircraft_v08.glb`

已核对事实：

- Blender 版本为 5.2.1 LTS，Godot 版本为 4.6.3。
- v08 共 2400 个对象；当前没有 Armature，也没有 Action。
- 机械臂已经具备可用的刚性 FK 控制层级：底座 Z 轴旋转、四个 Y 轴关节、工具 X 轴旋转和两只夹爪的 Y 轴滑动。
- 两组液压缸已经在 Blender 中使用朝向约束，但约束本身不能作为 Godot 最终动画依赖。
- 三根 `Robot_HydraulicHose*` 仍是 Curve，只分别跟随一个臂段；大幅折叠时不能保证跨关节两端连接，也不能直接作为最终 Godot 方案。
- v08 保存姿态实际上接近“机械臂伸到右侧发动机旁”的工作姿态，不是用户现在要求的折叠初始姿态。工具中心约在世界坐标 `(2.78, 3.55, 2.55)`，与右侧裸露发动机区域相邻。
- 当前 v08 GLB 可以被 Godot 导入，但没有骨架和动画，因此只能静态显示。

## 二、最终成果定义

完成后必须得到：

1. 一个保留完整机库场景的 v09 Blender 主文件。
2. 一套以折叠状态为默认 Rest Pose 的机械臂变形骨架。
3. 四个可以单独复用的动画：
   - `Robot_Deploy_OneShot`
   - `Robot_Work_Loop`
   - `Robot_Retract_OneShot`
   - `Robot_Maintenance_Full_OneShot`
4. 一个位于工具接触点的效果挂点骨骼 `SOCKET_FX_EngineContact`，本轮不创建火花。
5. 一个独立机械臂 GLB，以及一个包含新动画的完整场景 GLB。
6. 一个 Godot 机械臂动画测试场景，能够播放、循环、停止并回到折叠状态。
7. 自动验证数据、预览图/预览视频和检查报告。

## 三、动作设计基线

### 1. 折叠初始姿态

以 v08 当前控制器零值为参照，第一版折叠候选角度为：

| 控制器 | 候选角度 |
|---|---:|
| `CTRL_Robot_01_BaseYaw` | 0° |
| `CTRL_Robot_02_BasePitch` | +40° |
| `CTRL_Robot_03_Shoulder` | -30° |
| `CTRL_Robot_04_Elbow` | -40° |
| `CTRL_Robot_05_Wrist` | -70° |
| `CTRL_Robot_06_ToolRoll` | 0° |

该候选姿态已经进行只读试摆：机械臂能够折回底座附近；肩部液压端点距离约为当前工作姿态的 84.97%，肘部约为 74.74%。这些角度只是自动求解的起点，执行 AI 可在每个关节 ±10° 内自动调整，以解决碰撞、液压行程或视觉问题。

### 2. 动画节奏

统一使用 24 fps。

| 动画 | 帧范围 | 时长 | 内容 |
|---|---:|---:|---|
| `Robot_Deploy_OneShot` | 1–72 | 3 秒 | 从折叠状态唤醒、抬升、展开并靠近发动机 |
| `Robot_Work_Loop` | 1–96 | 4 秒 | 在发动机附近小幅抬起、放下、轻微偏转并回到循环起点 |
| `Robot_Retract_OneShot` | 1–72 | 3 秒 | 先脱离发动机，再按腕、肘、肩、底座顺序折回 |
| `Robot_Maintenance_Full_OneShot` | 1–288 | 12 秒 | 折叠停留 1 秒 → 展开 3 秒 → 工作 4 秒 → 折回 3 秒 → 折叠停留 1 秒 |

`Robot_Work_Loop` 不做夸张挥舞。主要动作幅度建议为：底座偏转不超过 ±2°、肘/腕摆动约 4°–8°、工具滚转不超过 ±8°、夹爪单侧滑动不超过 0.015 米。动作应让玩家看出机械臂正在工作，同时避免像角色手臂一样柔软。

工作循环预留两次明显接触时刻；完整动画建议在第 121 帧和第 169 帧记录 `FX_CONTACT` 事件。本轮只保留效果挂点和事件清单，火花以后在 Godot 中制作。

## 四、依赖顺序

```text
大任务1 现状冻结与姿态求解
  └─验收─> 大任务2 建立可导出的骨架
              └─验收─> 大任务3 处理液压缸与软管
                            └─验收─> 大任务4 制作四段动画
                                          └─验收─> 大任务5 烘焙并导出 GLB
                                                        └─验收─> 大任务6 Godot 实机接入测试
```

整体以顺序执行为主。只有预览渲染和自动数值检查可以在动画制作完成后并行运行；骨架、软管和动画不能同时开工，否则后续修改骨骼会使已有关键帧失效。

---

## 大任务 1：冻结 v08，确定折叠姿态和安全运动范围

### 小任务 1.1：建立 v09 工作批次

负责：执行 AI  
产出物：新的 v09 批次目录、v08 文件哈希、输入文件清单。  
验收标准：v08 文件哈希在工作前后完全一致；所有新文件均位于 v09 批次。  
不过怎么办：停止后续任务，把未完成的 v09 临时副本移到 `/tmp` 后从 v08 重新复制；不得修改 v08。

### 小任务 1.2：自动求解并保存折叠候选姿态

负责：执行 AI  
产出物：至少 3 个折叠候选姿态、关节角度 JSON、同机位对比图。  
验收标准：每个候选姿态最低点不低于 `Z=-0.005m`；除工具接触区外不与飞机相交；液压杆没有穿出缸体封闭端；机械臂末端收回到底座附近；最终选择一个候选作为 Rest Pose。  
不过怎么办：先在表中给出的候选角度周围逐关节 ±10° 搜索；仍不过则只允许调整液压缸安装/可见行程，不改变飞机和机库。

### 本大任务执行 Prompt

```xml
<task>
读取 v08 Blender 主文件和 v08 报告，创建独立 v09 工作批次。不要覆盖任何旧文件。只处理机械臂。以 BasePitch +40°、Shoulder -30°、Elbow -40°、Wrist -70° 为第一候选，通过自动角度搜索生成至少 3 个折叠姿态，检查地面、飞机、机械臂自碰撞和液压行程，选择安全且视觉最清楚的折叠姿态。将该姿态定义为后续机械臂骨架的默认 Rest Pose。
</task>
<structured_output_contract>
输出新的 Blender 工作文件、候选角度 JSON、同机位预览图、碰撞与液压检查结果、最终选择理由。
</structured_output_contract>
<default_follow_through_policy>
对低风险参数自动迭代，不因普通角度选择暂停；只有必须改变飞机、机库或机械臂主体造型时才停止说明。
</default_follow_through_policy>
<grounding_rules>
所有对象名、关节轴、坐标和碰撞结论必须来自实际文件或脚本检查，不得猜测。
</grounding_rules>
<verification_loop>
逐候选检查 Z 最低点、飞机碰撞、机械臂自碰撞、两组液压端点距离和杆体可见重叠；失败就调整后重测。
</verification_loop>
<action_safety>
旧批次只读；不得修改飞机、机库、灯光、相机和旧渲染成果。
</action_safety>
```

---

## 大任务 2：建立面向 Godot 的机械臂骨架

### 小任务 2.1：建立核心变形骨架

负责：执行 AI  
产出物：`RIG_RobotArm`，包含 Root、BaseYaw、BasePitch、Shoulder、Elbow、Wrist、ToolRoll、Jaw_L、Jaw_R 和效果挂点骨骼。  
验收标准：骨骼轴与 v08 控制节点轴一致；骨架 Rest Pose 为选定折叠状态；根骨位置/旋转/缩放为 `(0,0,0)`、`(0,0,0)`、`(1,1,1)`；效果挂点随工具骨运动。  
不过怎么办：退回小任务 1.2 修正折叠姿态或关节轴；不得用补偿性非统一缩放掩盖错误。

### 小任务 2.2：建立保留编辑源的导出副本

负责：执行 AI  
产出物：`EXPORT_RobotArm` 集合；原始细节对象仍保留在作者集合中。  
验收标准：每个刚性零件只受一个对应骨骼 100% 权重控制；权重和误差不超过 `1e-5`；没有跨关节混合导致金属件弯曲；导出副本原点和缩放规范。  
不过怎么办：按活动臂段重新分组；出现零件归属不明时，依据 v08 的父子层级而不是物体距离分配。

### 本大任务执行 Prompt

```xml
<task>
在已通过验收的 v09 文件中，为机械臂建立名为 RIG_RobotArm 的可导出骨架。骨架层级必须对应 v08 的 FK 控制层级，并以折叠姿态作为 Rest Pose。保留原始可编辑模型，另建 EXPORT_RobotArm 导出集合；所有刚性金属零件使用单骨骼 100% 权重，禁止跨关节软蒙皮。增加 SOCKET_FX_EngineContact 骨骼，位置对准工具与右侧发动机的预定接触点。
</task>
<structured_output_contract>
输出 v09 Blender 文件、骨骼清单、物体到骨骼映射 JSON、权重检查 JSON 和骨架预览图。
</structured_output_contract>
<completeness_contract>
覆盖机械臂所有可见零件，不留下仍跟随旧 Empty 而不跟随导出骨架的活动零件。
</completeness_contract>
<verification_loop>
逐骨骼做小角度测试并恢复；验证子级跟随、刚性权重、Rest Pose、根变换和效果挂点。
</verification_loop>
<action_safety>
只修改机械臂作者数据和导出副本；不得合并或重绑定飞机与机库对象。
</action_safety>
```

---

## 大任务 3：使液压缸和软管能够随骨架运动并导出

### 小任务 3.1：建立液压缸的可烘焙骨骼驱动

负责：执行 AI  
产出物：肩部和肘部液压缸的 Barrel/Rod 视觉骨骼与约束。  
验收标准：从折叠到工作姿态逐帧检查，缸体始终朝向另一端固定销；活塞杆与缸体始终有至少 `0.08m` 可见重叠；没有杆体穿出缸体封闭端。  
不过怎么办：先调整折叠角度；若仍失败，再调整液压杆可见长度或安装点，并在报告中记录，不能偷偷缩放整条机械臂。

### 小任务 3.2：把三根 Curve 软管转换为导出网格

负责：执行 AI  
产出物：三根软管的网格导出副本，每根配置 4–6 根软管骨骼和规范化权重。  
验收标准：导出集合中不存在 Curve；每根软管两端在全部动画帧中与安装点误差不超过 `0.01m`；没有突然折角、断开或穿过主要关节壳体。  
不过怎么办：增加一根中间软管骨骼或重新分配渐变权重；最多 6 根仍不能解决时，回到软管路径设计，不继续做动画。

### 本大任务执行 Prompt

```xml
<task>
把 v08 两组液压约束和三根 Robot_HydraulicHose Curve 转换为 Godot 可用的骨骼动画方案。作者控制约束可以保留，但最终导出数据必须是网格、骨架和烘焙骨骼关键帧，不得依赖 Blender Curve、Hook、Driver 或 Constraint 在 Godot 中继续计算。每根软管使用 4–6 根骨骼，保持两端连接并获得平滑弯曲。
</task>
<structured_output_contract>
输出液压骨骼清单、软管骨骼与权重清单、全帧端点误差、最小液压重叠量和问题帧截图。
</structured_output_contract>
<default_follow_through_policy>
允许自动增加中间软管骨、调整权重和低风险曲线路径；不允许改变飞机或机库。
</default_follow_through_policy>
<verification_loop>
在折叠、半展开、接触和折回四类姿态中检查，并在最终动画完成后再逐帧复查。
</verification_loop>
<action_safety>
保留原始 Curve 作为隐藏作者数据，只在 EXPORT_RobotArm 中使用转换后的网格副本。
</action_safety>
```

---

## 大任务 4：制作可复用的机械臂动画片段

### 小任务 4.1：制作展开动画

负责：执行 AI  
产出物：`Robot_Deploy_OneShot`，72 帧。  
验收标准：第 1 帧为折叠 Rest Pose，第 72 帧工具效果挂点距预定发动机接触面不超过 `0.03m`；过程中机械臂主体与飞机保持至少 `0.03m` 间隙，工具接触区除外。  
不过怎么办：调整中间姿态和先后顺序；仍碰撞则退回大任务 1 重新选择折叠姿态。

### 小任务 4.2：制作工作循环

负责：执行 AI  
产出物：`Robot_Work_Loop`，96 帧，以及两次 `FX_CONTACT` 时间记录。  
验收标准：第 1 帧和第 96 帧所有导出骨骼位置误差小于 `0.0001m`、旋转误差小于 `0.05°`；循环播放 10 次无可见跳帧；至少两次清楚的抬起—放下动作；除工具外不与飞机相交。  
不过怎么办：缩小动作幅度或改用腕部与工具滚转表达工作；不能通过加快速度掩盖穿模。

### 小任务 4.3：制作折回动画

负责：执行 AI  
产出物：`Robot_Retract_OneShot`，72 帧。  
验收标准：工具先离开发动机至少 `0.10m` 再开始大幅折叠；第 72 帧与折叠 Rest Pose 的位置误差小于 `0.0001m`、旋转误差小于 `0.05°`。  
不过怎么办：增加脱离阶段帧数但总时长最多增加到 4 秒；仍碰撞则修改中间姿态。

### 小任务 4.4：组装完整动画

负责：执行 AI  
产出物：`Robot_Maintenance_Full_OneShot`，288 帧。  
验收标准：严格按照 1 秒停留、3 秒展开、4 秒工作、3 秒折回、1 秒停留；第 1 帧和第 288 帧完全一致；完整播放 3 次没有穿模、抽动、软管断开或液压异常。  
不过怎么办：定位首个失败帧，修复所属片段后重新生成完整动画；不能只修完整动画副本而让模块动画保持错误。

### 本大任务执行 Prompt

```xml
<task>
基于已验收的 RIG_RobotArm 制作四个独立 Action：Robot_Deploy_OneShot 72 帧、Robot_Work_Loop 96 帧、Robot_Retract_OneShot 72 帧、Robot_Maintenance_Full_OneShot 288 帧，统一 24 fps。完整动画从折叠开始，展开接近右侧发动机，工作循环中小幅抬起和放下并预留两次接触事件，最后先脱离发动机再折回初始姿态。本轮不制作火花、烟雾、声音或飞机动画。
</task>
<structured_output_contract>
输出四个命名准确的 Action、完整时间表、接触事件 JSON、低清预览视频和逐帧检查报告。
</structured_output_contract>
<default_follow_through_policy>
在关节安全范围内自动微调缓入缓出、停顿和小幅回弹，不因普通动画审美参数暂停。
</default_follow_through_policy>
<completeness_contract>
模块动画和完整动画都必须存在并保持一致；不能只做一条不可复用的总时间轴。
</completeness_contract>
<verification_loop>
检查首尾姿态、循环接缝、地面、飞机、自碰撞、液压缸和软管；发现失败帧后修复并从头重跑检查。
</verification_loop>
<action_safety>
根骨保持静止，不移动机械臂世界位置；不加入本轮范围外的火花、灯光、摄像机和飞机动作。
</action_safety>
```

---

## 大任务 5：烘焙动画并导出 GLB

### 小任务 5.1：烘焙导出骨架

负责：执行 AI  
产出物：只包含最终骨骼关键帧的导出数据。  
验收标准：所有 Action 以 24 fps 逐帧烘焙；导出集合不依赖 Constraint、Driver、Curve 或作者控制 Empty；根骨无位移；动画名称不被改写。  
不过怎么办：重新烘焙失败的骨骼通道；若动作名称冲突，先清理重复 Action 数据块再导出。

### 小任务 5.2：输出独立机械臂和完整场景 GLB

负责：执行 AI  
产出物：`RobotArm_ARES_Service_v09.glb` 和 `Red_Horizon_ARES07_Aircraft_v09.glb`。  
验收标准：把两个 GLB 重新导回空 Blender 文件后，均能看到骨架和四个动画；独立机械臂 GLB 根节点为零变换；完整场景与 v08 静态对象世界位置误差不超过 `0.001m`。  
不过怎么办：检查导出选择集、骨架应用缩放和动画导出模式；未通过不得复制进 Godot 资源目录。

### 本大任务执行 Prompt

```xml
<task>
将机械臂所有最终动作逐帧烘焙到导出骨架，移除 Godot 无法计算的运行时依赖，然后导出独立机械臂 GLB 和包含新机械臂动画的完整场景 GLB。独立资产根节点必须为零变换；完整场景必须保持 v08 其他对象的位置和材质分配。
</task>
<structured_output_contract>
输出两个 GLB、导出设置 JSON、GLB 重新导入检查结果、文件哈希和动画清单。
</structured_output_contract>
<completeness_contract>
四个动画、骨架、软管网格、液压件和效果挂点都必须出现在 GLB 中。
</completeness_contract>
<verification_loop>
不要只相信导出日志；必须将 GLB 导回空文件并逐个播放四个动画，比较首尾姿态和对象数量。
</verification_loop>
<action_safety>
Godot 现有 v08 GLB 不覆盖；v09 使用新文件名，测试通过后再修改场景引用。
</action_safety>
```

---

## 大任务 6：在 Godot 4.6.3 中完成自动接入验收

### 小任务 6.1：建立隔离测试场景

负责：执行 AI  
产出物：Godot 机械臂动画测试场景和最小测试脚本。  
验收标准：导入后场景树中存在 `Skeleton3D` 和 `AnimationPlayer`；四个动画名称完全一致；导入采样率设为 24 fps；测试场景不改动正式主场景逻辑。  
不过怎么办：检查 GLB 动画导出模式和 Godot `.import` 设置；不能在 Godot 中手工重做骨骼动画来绕过导入失败。

### 小任务 6.2：验证播放、循环和复位

负责：执行 AI；用户负责最终目视确认。  
产出物：Godot 自动检查日志和一段完整播放录屏。  
验收标准：`Deploy → Work_Loop×3 → Retract` 连续运行后回到折叠状态；工作循环重复 10 次无跳变；完整动画播放 3 次；Godot 输出无缺失骨骼轨道或动画导入错误；效果挂点能被 `BoneAttachment3D` 定位。  
不过怎么办：如果 Blender 回导正常而 Godot 失败，修 Godot 导入设置；如果两边都失败，退回大任务 5；如果只有某段动作失败，退回大任务 4 对应片段。

### 本大任务执行 Prompt

```xml
<task>
在现有 godot_project 中以新文件名导入 v09 GLB，建立隔离的机械臂动画测试场景。确认 Skeleton3D、AnimationPlayer、四个动画和 SOCKET_FX_EngineContact 都存在。以 24 fps 导入，测试 Deploy、Work_Loop、Retract 和完整动画；不要制作火花，也不要改动玩家控制或游戏逻辑。
</task>
<structured_output_contract>
输出测试场景、最小测试脚本、Godot 无界面运行日志、动画与骨骼节点清单、完整播放录屏和最终验收结论。
</structured_output_contract>
<default_follow_through_policy>
自动修正低风险导入设置和资源路径；只有需要覆盖正式主场景或改变游戏逻辑时才停止说明。
</default_follow_through_policy>
<verification_loop>
运行 Godot 4.6.3 无界面检查，再进行可视播放验证；Deploy→Loop×3→Retract 后必须回到折叠状态。
</verification_loop>
<action_safety>
保留 v08 GLB 和当前 main.tscn；先在隔离测试场景验收，禁止直接覆盖正式资源。
</action_safety>
```

## 五、里程碑验收与停止标准

### 里程碑 A：骨架可用

通过条件：核心骨骼、刚性权重、液压和软管四项全部通过；任意一项失败都不能开始动画。

### 里程碑 B：动画可用

通过条件：四个 Action 均通过首尾、循环、碰撞和液压/软管检查。

### 里程碑 C：Godot 可用

通过条件：Godot 中能按名称播放所有动画，连续运行后准确回到折叠姿态。

停止标准：同一里程碑连续三轮自动调整仍未通过时，停止继续堆补丁，回到上一里程碑修改姿态、骨架映射或软管方案，并生成问题报告。

## 六、预计难度

- 核心刚性骨架：中等；v08 已经做好 FK 层级，基础较好。
- 液压缸：中等；需要把 Blender 约束结果烘焙为骨骼动画。
- 三根软管：中高；这是本轮最容易在大幅折叠和 Godot 导出时出问题的部分。
- 动作本身：中等；幅度小、节奏明确，不需要角色级复杂 IK。
- Godot 接入：中等偏低；关键在于最终 GLB 只依赖骨架和烘焙关键帧。

按照此计划，技术上的主要风险不是“机械臂能不能动”，而是“软管和液压缸在折叠全过程中是否始终合理，并且导入 Godot 后与 Blender 一致”。因此必须先解决骨架与附件，再开始正式关键帧动画。
