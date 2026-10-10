# ARES-07 v08 — 金属质感与机械活动结构

输入：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-08_0759_material_surface_refinement_v07/models/Red_Horizon_ARES07_Aircraft_v07.blend`。以 v07 材质修复结果为基础，保留 v06 飞机形体。

输出：`/Users/leozhang/Desktop/red horizon 3D/outputs/art/worlds/red_horizon_hangar/2026-09-08_1612_mechanical_articulation_v08/models/Red_Horizon_ARES07_Aircraft_v08.blend`。依照项目 AGENTS.md 使用独立批次，未覆盖来源文件。

## 本轮完成

- 飞机涂装、检修板、承力结构、发动机和裸露金属采用独立材质变体，收紧粗糙度和反射层次。机械臂黄色涂装与深色铸造外壳、机加工钢、液压杆分别处理。原机库共享材质、灯光、玻璃与轮胎保持原样。
- 机械臂新增 80 个独立结构细节对象：四组关节壳与轴承盖、固定螺栓、连接侧板、检修盖、底座法兰与锚栓、两组液压筒/活塞杆/耳环/销轴/支座、夹爪滑轨与滑座。螺栓、销轴等接触处采用安装所需的嵌合，不将机械安装接触误作全部分离的悬空装饰。
- 保留原机械臂各段网格独立性，建立底座 → 基部俯仰 → 肩 → 肘 → 腕 → 工具 → 两只夹爪的刚性父子层级。外壳固定端与输出端分别挂到对应关节。
- 飞机起落架、六只机轮及轮毂、座舱活动部分、机背检修盖；吊车桥架、小车、吊钩、卷筒、行走轮；六段门板及端部滚轮；维修平台脚轮和后部人员门均分别设置装配/活动节点。没有合并整机网格。
- `Animation_Controls` 集合共 66 个 Empty 节点。节点记录运动轴与用途，并锁定无关的编辑轴。原来的实体 Collections 保留。
- 两组液压驱动使用独立端点与朝向约束，吊车两根既有钢缆使用端点距离驱动长度。没有循环依赖。新增两个机械臂检查相机，原相机保留。

## 检查结果

- 原有 2252 个对象全部保留；原网格世界包围盒最大变化 0.000000477 米，属于浮点误差。
- 原相机和灯具变换无变化，非飞机/机械臂对象的材质分配无变化。
- 肩部、底座、座舱和机背盖板做过小角度跟随测试；夹爪、吊车桥架、小车和吊钩做过平移测试，全部恢复静止姿态。没有保存动画关键帧。
- 液压朝向在肩部 ±0.1 弧度测试中保持指向正确端点；吊钩提升 0.12 米时，两根钢缆端点误差均为 0 米（当前数值精度）。
- 门板最低点 7.491216 米；门体对象对 X±6.5 / Y[-32,-20] / Z[0,7] 的包围盒检测无交集。门板保持失效开启锁定。
- 无 ScaleHuman 人物。来源文件 SHA-256 复核通过。
- 已目视检查机械臂全貌、关节近景、飞机材质及玩家视角。第一轮发现的轴承盖朝向和支座伸出距离问题已修正，最终图为修正后结果。

## 后续骨架与动画接入

本版是**可编辑的刚性活动结构准备**，不是完成蒙皮与整套 IK 的动画成品。可将每段控制节点对应到刚性骨骼，所属网格整件绑定，避免跨关节混合权重。

机械臂当前使用 FK；软管随所属臂段移动，尚未建立跨关节软管变形或碰撞系统。完整大幅度作业动画仍需关节限位、IK、液压行程与周边碰撞校验。起落架已准备主轴和独立机轮，但未制作收放连杆求解与收纳舱。门板分段已整理，安全锁仍处于锁定状态，不能直接当作已完成的开关门动画。整块固定机翼、尾翼和静态箱体未为了动画准备而任意切开。

## 交付图

- `renders/final/01_Robot_v08.png`：机械臂结构与材料。
- `renders/final/02_Aircraft_v08.png`：飞机材质。
- `renders/final/03_Player_v08.png`：原玩家相机。
- `renders/final/04_Robot_Joints_v08.png`：关节与液压近景。
- `renders/final/01_Robot_Comparison.png`、`02_Aircraft_Comparison.png`：同相机、同灯光前后对照。来源预览为 32 样本，本版正式图为 96 样本；所有正式单图均为 Cycles 1600×1000。

完整对象及材质清单见 `data/build_manifest.json`，数值验证见 `data/validation.json`。

## 控制节点清单

| 控制节点 | 父节点 | 轴向 | 用途 |
|---|---|---|---|
| `CTRL_Robot_Root` | `—` | ASSEMBLY | Whole maintenance robot assembly |
| `CTRL_Robot_01_BaseYaw` | `CTRL_Robot_Root` | Z |  |
| `CTRL_Robot_02_BasePitch` | `CTRL_Robot_01_BaseYaw` | Y | Rigid FK joint; local Y hinge; separate stator and rotor |
| `CTRL_Robot_03_Shoulder` | `CTRL_Robot_02_BasePitch` | Y | Rigid FK joint; local Y hinge; separate stator and rotor |
| `CTRL_Robot_04_Elbow` | `CTRL_Robot_03_Shoulder` | Y | Rigid FK joint; local Y hinge; separate stator and rotor |
| `CTRL_Robot_05_Wrist` | `CTRL_Robot_04_Elbow` | Y | Rigid FK joint; local Y hinge; separate stator and rotor |
| `Robot_ShoulderHydraulic_BasePin` | `CTRL_Robot_02_BasePitch` | ASSEMBLY | Cylinder base anchor |
| `Robot_ShoulderHydraulic_RodPin` | `CTRL_Robot_03_Shoulder` | ASSEMBLY | Cylinder rod anchor |
| `Robot_ShoulderHydraulic_BarrelAim` | `Robot_ShoulderHydraulic_BasePin` | ASSEMBLY |  |
| `Robot_ShoulderHydraulic_RodAim` | `Robot_ShoulderHydraulic_RodPin` | ASSEMBLY |  |
| `Robot_ElbowHydraulic_BasePin` | `CTRL_Robot_03_Shoulder` | ASSEMBLY | Cylinder base anchor |
| `Robot_ElbowHydraulic_RodPin` | `CTRL_Robot_04_Elbow` | ASSEMBLY | Cylinder rod anchor |
| `Robot_ElbowHydraulic_BarrelAim` | `Robot_ElbowHydraulic_BasePin` | ASSEMBLY |  |
| `Robot_ElbowHydraulic_RodAim` | `Robot_ElbowHydraulic_RodPin` | ASSEMBLY |  |
| `CTRL_Robot_06_ToolRoll` | `CTRL_Robot_05_Wrist` | X | Tool carriage; local X roll preparation |
| `CTRL_Robot_Jaw_1` | `CTRL_Robot_06_ToolRoll` | Y | Independent jaw slide, matched Y motion |
| `CTRL_Robot_Jaw_2` | `CTRL_Robot_06_ToolRoll` | Y | Independent jaw slide, matched Y motion |
| `CTRL_Aircraft_Root` | `—` | ASSEMBLY | Aircraft assembly; do not move during environment review |
| `CTRL_Aircraft_Canopy_Hinge` | `CTRL_Aircraft_Root` | X | Aft canopy hinge; fixed rim stays on aircraft |
| `CTRL_Aircraft_DorsalHatch_Hinge` | `CTRL_Aircraft_Root` | Y |  |
| `CTRL_Aircraft_Nose_GearHinge` | `CTRL_Aircraft_Root` | X | Retraction pivot prepared; torque linkage IK is not solved |
| `CTRL_Aircraft_Nose_WheelSpin` | `CTRL_Aircraft_Nose_GearHinge` | X |  |
| `CTRL_Aircraft_Nose_WheelSpin.001` | `CTRL_Aircraft_Nose_GearHinge` | X |  |
| `CTRL_Aircraft_Port_GearHinge` | `CTRL_Aircraft_Root` | X | Retraction pivot prepared; torque linkage IK is not solved |
| `CTRL_Aircraft_Port_WheelSpin` | `CTRL_Aircraft_Port_GearHinge` | X |  |
| `CTRL_Aircraft_Port_WheelSpin.001` | `CTRL_Aircraft_Port_GearHinge` | X |  |
| `CTRL_Aircraft_Starboard_GearHinge` | `CTRL_Aircraft_Root` | X | Retraction pivot prepared; torque linkage IK is not solved |
| `CTRL_Aircraft_Starboard_WheelSpin` | `CTRL_Aircraft_Starboard_GearHinge` | X |  |
| `CTRL_Aircraft_Starboard_WheelSpin.001` | `CTRL_Aircraft_Starboard_GearHinge` | X |  |
| `CTRL_Crane_Root` | `—` | ASSEMBLY |  |
| `CTRL_Crane_BridgeTravel` | `CTRL_Crane_Root` | Y |  |
| `CTRL_Crane_TrolleyTravel` | `CTRL_Crane_BridgeTravel` | X |  |
| `CTRL_Crane_Hoist` | `CTRL_Crane_TrolleyTravel` | Z |  |
| `CTRL_Crane_RunwayWheel_Spin` | `CTRL_Crane_BridgeTravel` | X |  |
| `CTRL_Crane_RunwayWheel.001_Spin` | `CTRL_Crane_BridgeTravel` | X |  |
| `CTRL_Crane_RunwayWheel.002_Spin` | `CTRL_Crane_BridgeTravel` | X |  |
| `CTRL_Crane_RunwayWheel.003_Spin` | `CTRL_Crane_BridgeTravel` | X |  |
| `CTRL_Crane_LoadCable_Upper` | `CTRL_Crane_TrolleyTravel` | ASSEMBLY |  |
| `CTRL_Crane_LoadCable_Lower` | `CTRL_Crane_Hoist` | ASSEMBLY |  |
| `CTRL_Crane_LoadCable.001_Upper` | `CTRL_Crane_TrolleyTravel` | ASSEMBLY |  |
| `CTRL_Crane_LoadCable.001_Lower` | `CTRL_Crane_Hoist` | ASSEMBLY |  |
| `CTRL_Door_FailOpen_Root` | `—` | ASSEMBLY | Fail-open locked assembly; clearance must remain 13 x 7 m |
| `CTRL_Door_Stage_01_LOCKED` | `CTRL_Door_FailOpen_Root` | ASSEMBLY | Safety pawls engaged: locked rest stage. Repair/release required before animation. |
| `CTRL_Door_Telescopic_01_EndRoller_West_Spin` | `CTRL_Door_Stage_01_LOCKED` | X |  |
| `CTRL_Door_Telescopic_01_EndRoller_East_Spin` | `CTRL_Door_Stage_01_LOCKED` | X |  |
| `CTRL_Door_Stage_02_LOCKED` | `CTRL_Door_FailOpen_Root` | ASSEMBLY | Safety pawls engaged: locked rest stage. Repair/release required before animation. |
| `CTRL_Door_Telescopic_02_EndRoller_West_Spin` | `CTRL_Door_Stage_02_LOCKED` | X |  |
| `CTRL_Door_Telescopic_02_EndRoller_East_Spin` | `CTRL_Door_Stage_02_LOCKED` | X |  |
| `CTRL_Door_Stage_03_LOCKED` | `CTRL_Door_FailOpen_Root` | ASSEMBLY | Safety pawls engaged: locked rest stage. Repair/release required before animation. |
| `CTRL_Door_Telescopic_03_EndRoller_West_Spin` | `CTRL_Door_Stage_03_LOCKED` | X |  |
| `CTRL_Door_Telescopic_03_EndRoller_East_Spin` | `CTRL_Door_Stage_03_LOCKED` | X |  |
| `CTRL_Door_Stage_04_LOCKED` | `CTRL_Door_FailOpen_Root` | ASSEMBLY | Safety pawls engaged: locked rest stage. Repair/release required before animation. |
| `CTRL_Door_Telescopic_04_EndRoller_West_Spin` | `CTRL_Door_Stage_04_LOCKED` | X |  |
| `CTRL_Door_Telescopic_04_EndRoller_East_Spin` | `CTRL_Door_Stage_04_LOCKED` | X |  |
| `CTRL_Door_Stage_05_LOCKED` | `CTRL_Door_FailOpen_Root` | ASSEMBLY | Safety pawls engaged: locked rest stage. Repair/release required before animation. |
| `CTRL_Door_Telescopic_05_EndRoller_West_Spin` | `CTRL_Door_Stage_05_LOCKED` | X |  |
| `CTRL_Door_Telescopic_05_EndRoller_East_Spin` | `CTRL_Door_Stage_05_LOCKED` | X |  |
| `CTRL_Door_Stage_06_LOCKED` | `CTRL_Door_FailOpen_Root` | ASSEMBLY | Safety pawls engaged: locked rest stage. Repair/release required before animation. |
| `CTRL_Door_Telescopic_06_EndRoller_West_Spin` | `CTRL_Door_Stage_06_LOCKED` | X |  |
| `CTRL_Door_Telescopic_06_EndRoller_East_Spin` | `CTRL_Door_Stage_06_LOCKED` | X |  |
| `CTRL_MaintenancePlatform_Caster_Spin` | `—` | X |  |
| `CTRL_MaintenancePlatform_Caster.001_Spin` | `—` | X |  |
| `CTRL_MaintenancePlatform_Caster.002_Spin` | `—` | X |  |
| `CTRL_MaintenancePlatform_Caster.003_Spin` | `—` | X |  |
| `CTRL_Rear_PersonnelDoor_Hinge` | `—` | Z |  |
| `CTRL_Crane_WinchSpin` | `CTRL_Crane_TrolleyTravel` | X | Independent winch rotation |
