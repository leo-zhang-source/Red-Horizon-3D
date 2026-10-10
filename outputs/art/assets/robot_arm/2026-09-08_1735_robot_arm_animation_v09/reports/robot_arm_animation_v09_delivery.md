# ARES-07 机械臂 v09 交付与验收报告

完成日期：2026-09-09；批次起始日期：2026-09-08。依据 `robot_arm_animation_plan_v09.md` 顺序执行六个大任务。

## 交付结论

独立机械臂资产、保留原机库的 Blender 主文件、四段骨骼动画、两份 GLB 和隔离 Godot 测试场景已完成。里程碑 A（骨架与附件）、B（动画）、C（Godot 自动测试）均通过。本轮未制作火花、烟雾、声音、飞机、挡轮器或电缆动画。最终视觉确认由用户结合录屏完成。

- [预览与下载页](../previews/index.html)
- [Blender 主文件](../models/Red_Horizon_ARES07_Aircraft_v09.blend)
- [独立机械臂 GLB](../exports/RobotArm_ARES_Service_v09.glb)
- [完整场景 GLB](../exports/Red_Horizon_ARES07_Aircraft_v09.glb)
- [Godot 完整播放录屏](../previews/Robot_Maintenance_Godot_v09.mp4)
- [Blender 完整动作预览](../previews/Robot_Maintenance_Blender_v09.mp4)
- [骨骼检查图](../renders/preview/rig_bones_v09.png)

## 源文件与当前项目状态

首次读取的 v08 实际包含 **2399 个对象、0 个 Armature、0 个 Action**，比计划中的对象计数少 1；骨架和动作均以实际文件为依据。作者控制层级、三根 Curve 软管和两组液压朝向约束与计划一致。

2026-09-08 21:20 前核对，原 v08、Godot 项目设置、main.tscn 和原 v08 GLB 均与首次输入哈希一致。暂停期间，v08 于 22:00 更新，主场景随后改为 v10，并新增玩家控制；旧 Godot v08 GLB 已由其他项目工作移除。不能把当前旧路径的哈希一致性标为通过。

2026-09-09 续作时，从原目录 `.blend1` 找回了**字节完全一致的首次 v08 输入**，保存为 [v08_frozen_input.blend](../backups/v08_frozen_input.blend)。SHA-256：`c7a8e8b0170659bd477e521e3bc6493cce26da77b707adee84cd70e67a460f38`。本批次继续使用这一冻结基线；没有回滚新 v08，没有替换正式 v10 主场景、玩家脚本或当前项目设置。续作前后这些现有文件哈希一致，见 [续作审计](../data/input_resume_audit_2026-09-09.json) 和 [交付审计](../data/delivery_validation.json)。

因此，本批次完整 GLB 保留的是**首次 v08 布局**；正式 v10 中的老化贴图、最新照明和玩家逻辑没有合并进本批次。独立机械臂 GLB 供后续正式整合使用。

## 姿态、骨架与附件

- 进行了 625 组邻近角度搜索。原候选 `+40/-30/-40/-70` 与右翼相交，未采用。
- 最终折叠角度：BaseYaw 0°、BasePitch +40°、Shoulder −20°、Elbow −30°、Wrist −70°、ToolRoll 0°。工具中心距底座的水平距离约 1.566 米。三个通过候选及同机位图片见 [候选数据](../data/accepted_fold_candidates.json) 与预览页。
- 工作姿态的 BasePitch 改为 +1.75°，消除原 v08 夹爪进入发动机表面的情况。工具接触挂点距表面约 1.066 厘米。
- `RIG_RobotArm` 共 32 根骨骼：9 根核心 FK/夹爪骨、4 根液压骨、18 根软管骨和 1 根 `SOCKET_FX_EngineContact`。
- 根骨和骨架对象均为零位移、零旋转、单位缩放。所有动作中根骨固定。
- 92 个刚性零件保留为独立导出网格，每个顶点仅一个骨骼、权重 1.0，权重和误差为 0。逐关节跟随检查最大误差约 0.0029 毫米。
- 原始物体、控制 Empty、Curve 和约束保存在隐藏的 `AUTHOR_RobotArm` 集合。`EXPORT_RobotArm` 为骨架及 95 个网格（92 刚体 + 3 软管），不存在 Curve、Constraint、Driver 或作者 Empty 的运行时依赖。
- 三根软管各使用 6 根骨骼、41 圈截面、每圈 12 顶点和规范化渐变权重。第一轮发现后轴承盖边缘干涉，已回退软管阶段，向外调整路径并重建后续动画；失败记录保留在 [geometry_round1_rejected.json](../data/geometry_round1_rejected.json)。

## 四段动画

统一 24 fps，逐帧烘焙位置、四元数旋转与缩放。

| Action | Blender 作者帧 | GLB/Godot 时长 |
|---|---|---|
| `Robot_Deploy_OneShot` | 1–72 | 3 秒 |
| `Robot_Work_Loop` | 1–96 | 4 秒 |
| `Robot_Retract_OneShot` | 1–72 | 3 秒 |
| `Robot_Maintenance_Full_OneShot` | 1–288 | 12 秒 |

完整动画：1–24 帧折叠停留；25–96 展开；97–192 工作；193–264 折回；265–288 折叠停留。模块与完整片段逐帧对应。工作中两次主要抬起—落下，加一次较小的整理动作；最大肘部摆动 4°、腕部 6°、底座 ±0.6°、工具滚转 ±5°、夹爪单侧滑动 0.006 米。

`FX_CONTACT` 记录于工作片段第 25/73 帧、完整动画第 121/169 帧（5.0/7.0 秒）。[事件清单](../data/contact_events.json) 与 GLB 动画 extras 均保留这些记录。挂点可由 `BoneAttachment3D` 定位；本轮没有效果实例。

Blender 的 N 个作者采样帧覆盖 (N−1)/24 秒，因此 GLB 在精确的 3/4/3/12 秒终点补入相同姿态的保持边界。作者 Action 仍保持指定的 1–N 帧。这避免导入后得到 2.958 秒或 11.958 秒的片段。

## 验证结果

| 检查 | 实测结果 |
|---|---:|
| 检查的动画帧总数 | 528 |
| 导出网格最低 Z | 0 米 |
| 主体到飞机的保守边缘间隙下界 | 0.188242 米 |
| 三根软管最大端点误差 | 0.000003109 米 |
| 液压杆与缸体最小轴向重叠 | 0.269690 米 |
| 液压杆至缸体封闭端最小轴向余量 | 0.157392 米 |
| 折回前工具先行脱离量 | 0.156267 米 |
| Blender 工作循环/完整动画首尾位置与角度误差 | 0 / 0 |
| GLB 回导静态网格包围盒最大误差（2196 个对象） | 0.000003099 米 |
| Godot 对 Blender 骨骼采样最大位置误差 | 0.000002092 米 |
| Godot BoneAttachment3D 挂点误差 | 0 米 |

碰撞检查使用实际评估网格的 BVH 三角形相交、最低点及最多 2 厘米间隔的边缘采样，边缘间隙扣除 1 厘米采样不确定量。工具也完成无飞机三角形相交检查。自碰撞保留原装配中的轴承、销轴和缸杆嵌合；新增底座接触通过交点计算确认位于原转轴壳体内部。该检查是离散动画帧的几何验收，不等同于连续体积碰撞或工业机械行程认证。

- [骨架/权重数据](../data/core_rig_validation.json)
- [物体—骨骼映射](../data/object_bone_mapping.json)
- [动画与首尾检查](../data/animation_validation.json)
- [528 帧网格检查](../data/baked_geometry_validation.json)
- [GLB 回导检查](../data/glb_roundtrip_validation.json)
- [Godot 自动验收](../data/godot_validation.json)

## Godot 接入与使用

当前项目中新增 `res://v09_robot_test/robot_animation_test.tscn`，正式 `main.tscn` 保持 v10 引用。可直接打开测试场景并按 F6，或运行本批次 [启动脚本](../scripts/run_robot_test.command)。

- 1–4：分别播放展开、工作循环、折回和完整动画。
- Space：暂停/恢复；折叠空闲时开始完整演示。
- R：停止并回到折叠 Rest Pose。
- “Deploy > Work x3 > Retract”：运行连续组合并复位。

两份 GLB 都在 Godot 4.6.3 中验证了四个命名动画、32 根骨骼、24 fps 导入、十次工作循环、三次完整动画、连续组合和复位。另对测试界面的所有播放按钮、暂停、恢复和复位进行了实际脚本调用检查。最终日志无动画导入、缺失骨骼轨道或脚本错误。

Godot 默认优化曾造成最高约 1.3 厘米的动作偏差，已在两个新资产的 `PATH:AnimationPlayer` 导入设置中关闭 optimizer/compression。设置依据与实际复测一致，参见 [Godot 官方导入器源码](https://github.com/godotengine/godot/blob/4.6-stable/editor/import/3d/resource_importer_scene.cpp)。没有在 Godot 内重做动画。

## 材质与预览边界

Blender 主文件保留完整原材质。GLB 对程序化节点的支持有限，原黄色涂装导出时会丢失颜色；本批次仅对机械臂该材质补入原 diffuse 颜色 `(0.70, 0.43, 0.095)` 和依据原粗糙度节点计算的均值 0.31。完整程序化细节仍在 Blender 中，GLB 未进行整场景贴图烘焙。

飞机和机库的材质分配与冻结输入一致；重复及未使用材质槽由 GLB 合并，回导检查按实际被面使用的材质名称核对。旧场景的其他程序化材质在隔离 Godot 预览中可能偏灰白，最新 v10 的贴图不在此资产中。

隔离测试场景屏蔽导入灯的显示，使用自己的检查灯光，便于查看动作；原 Blender 相机、灯光和 GLB 灯参数未被修改。Blender 预览为 480×312、12 个渲染采样/秒编码为 24 fps；Godot 录屏为 1280×720、24 fps、完整 12 秒。

## 可复现与审计

构建、姿态搜索、绑定、烘焙、导出、回导、Godot 安装和验证脚本均位于 `scripts/`，Godot 脚本及最终 `.import` 设置镜像位于 `godot/`。历史阶段工作文件位于 `models/`，正式入口为 `Red_Horizon_ARES07_Aircraft_v09.blend`。原始候选模型仅作过程记录，以 `selected_pose.json` 和正式主文件为最终依据。

所有正式文件哈希见 [delivery_manifest.json](../data/delivery_manifest.json)。本批次不自动替换正式 v10 中的静态机械臂；将独立机械臂接入当前正式游戏时，应针对 v10 的最终布局再做整合检查。
