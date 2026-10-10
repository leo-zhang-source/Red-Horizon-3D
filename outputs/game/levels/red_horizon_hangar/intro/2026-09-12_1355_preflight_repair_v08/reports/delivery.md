# 阶段 3 修复交付 · 2026-09-12

已按本次确认沿用 Red Horizon 3D 正式工程、v11 机库和 v09 机械臂。旧提示中的一号游戏路径与仅用 v06 不再作为本次输入。v06、v11 原始 Blender 文件均未改动，未读取 v03/v04/v05 美术输入。

## 现在进度与问题

| 阶段 | 实际状态 |
|---|---|
| 1 独立 3D 工程和场景 | 已有；正式工程为本项目 godot_project |
| 2 上楼、登机、关闭步行 | 已有，本轮 30 项回归通过 |
| 3 起飞准备 | 现有 P 触发版本的收臂和插头穿地已修复；可运行、已录制 |
| 3 原始方案的自动登机运镜 | 尚未接入，当前仍登机立即切视角，再按 P 准备 |
| 4 固定方向推出机库 | 未实现；只有状态枚举，不代表已有控制器 |
| 5 自由飞行与动态追尾 | 未实现；当前镜头只检查停放状态 |
| 6 两游戏隔离 | 已有，本轮未修改或运行旧 2D 工程 |

本轮发现的实际问题：上一批次顺序收臂在发动机、右机翼有 9 条采样交叠；更密采样又发现 3.25 秒插头锁环穿地。README、项目边界说明和当前批次链接仍停在阶段 2，阶段 3 与两次学习归档尚未登记。现在代码、进度说明和索引一起更新；旧失败证据保留。

## Mac 运行方式

打开本项目 `godot_project/project.godot`，名称 **Red Horizon 3D**。外部修改提示选 Reload。

1. F5（或 fn+F5／运行项目）进入机库；也可打开 `场景/机库开场3D/hangar_intro_3d.tscn` 后 F6。
2. WASD 上左侧楼梯，走到“登机位置”，平视飞机，按 E 或点击飞机。
3. 镜头切到飞机后上方；按 **P** 播放约 **6.8 秒**准备：拔插头、收线、撤轮挡、机械臂退出接触后依次折叠并转向停放、发动机亮起。
4. 飞机仍停放，起落架保持放下。R 重来；Esc 释放鼠标。W 暂时不能推进。

保留 P 是沿用现有分阶段验收入口；未把它说成原始“点击后自动完成全部登机准备”已经实现。下一次继续先补齐阶段 3 的自动串联和镜头过渡，验收后再进入阶段 4；本轮不越过阶段边界。

## 本轮文件变更

- `godot_project/场景/机库开场3D/preflight_3d.gd`：唯一修改的游戏运行脚本。先沿正式烘焙动画退出接触区，再按 Wrist → Elbow → Shoulder → BasePitch 开始折叠，最后转底座；保留软管和液压件更新。插头按所有子网格包围盒计算地面最低点。
- `godot_project/场景/机库开场3D/README.md`、根 README、AGENTS、`docs/PROJECT_BOUNDARIES.md`：说明现有 P 触发准备及未实现范围。
- `docs/HANGAR_INTRO_PROGRESS.md`、本批次报告、脚本、JSON、日志、MP4 与特写：新增审计和交付。
- `docs/run_registry.json`、自动生成索引、`current/hangar_intro`：登记本修复，并补记三个遗漏的历史批次，历史待交付不误标完成。
- `.tscn`、GLB、贴图、原 `main.tscn`、`project.godot`、原玩家/画质脚本、机械臂组件均未改动。没有新增 stretch；未增加装饰或战斗代码。

## 所有准备参数

位置：`godot_project/场景/机库开场3D/preflight_3d.gd` 顶部 `@export`。Preflight 由运行时创建，停止游戏后改这里的默认值，再重跑；不是在机库根节点 Inspector 中改。建议保留以下已验证值，改轨迹必须重验。

| 变量 | 已验证建议值 | 作用 |
|---|---:|---|
| duration | 6.8 秒 | 整段准备时长；当前各段时点固定，勿调到 6.4 秒以下 |
| plug_withdrawal | 0.28 米 | 拔出距离，增大会向飞机外侧退出更多 |
| unlock_angle_degrees | 35° | 插头解锁转角 |
| cable_retain_length | 0.55 米 | 电源柜外保留线长，增大会留下更长活动线 |
| plug_floor_clearance | 0.16 米 | 插头原点最低高度 |
| plug_mesh_floor_clearance | 0.04 米 | 新增：整个插头/锁环包围盒最低净距，增大会更离地 |
| arm_clearance_fraction | 0.55 | 新增：顺序折叠前先走过烘焙回收路径的比例，增大退出更充分；改动需检查中间轨迹 |
| chock_outward_distance | 1.0 米 | 六个轮挡横向撤出距离 |
| parked_base_yaw_degrees | 90° | 折叠后的基座停放转角 |
| engine_emission | 1.8 | 发动机发光强度 |
| vibration_amplitude | 0.006 米 | 启动轻振幅度，结束归零 |

`_update_robot()`：1.0–1.65 秒退出接触区；Wrist 1.65–2.25，Elbow 1.95–2.8，Shoulder 2.35–3.25，BasePitch 2.8–3.8 秒，起始顺序末端优先、动作有重叠；3.8–4.5 秒底座转向。不是各关节完全结束后下一个才动。

`hangar_intro_3d.gd` 根节点参数：`chase_distance=10`、`chase_height=3.8`、`chase_look_ahead=3`（米），`chase_fov=62`（度）；距离增大镜头更远，高度增大更俯视，FOV 增大看得更广。`interaction_distance=1.8`、`ramp_landing_length=0.4`（米），`boarding_area_size=(1.3,2.2,2.6)`；分别控制交互距离、坡顶衔接长度和交互范围。根节点可在 Inspector 调整。

原玩家 `player/player.gd`：`walk_speed=3.4`、`sprint_speed=6.2`、`jump_velocity=4.0`、`mouse_sensitivity=0.0022`；本轮未改。灯光、环境仍取自 `main.tscn`，画质仍由原 Quality 控制。

## 证据与演示

- [测试报告](test_report.md)：覆盖范围、数字、限制。
- [连续演示](../previews/stage3_continuous.mp4)：本轮正式资源的隔离副本，Godot 实际渲染，脚本驱动走路、点击、P；不是用户手动操作录屏。只展示当前已实现段落，没有飞出或自由飞行。
- [收线特写](../renders/preview/03_cable_returned.png)；[收臂全景](../renders/preview/05_arm_parked_wide.png)。
