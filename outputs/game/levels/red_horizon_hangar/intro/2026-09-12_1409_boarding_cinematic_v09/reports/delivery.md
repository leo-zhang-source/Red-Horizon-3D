# 第三阶段完成：自动登机运镜与起飞准备

在 Red Horizon 3D 的正式 v11 机库中，玩家在左侧平台按 E 或点击飞机后，立即锁定步行、关闭地面玩家碰撞，并自动播放约 6.8 秒准备流程。无需再按 P。原灯光、原移动/跳跃和 v08 已验证的收线收臂轨迹保留。

## Mac 运行

打开本项目 `godot_project/project.godot`（名称 Red Horizon 3D），外部修改提示选 Reload。F5／fn+F5／运行项目；也可打开 `场景/机库开场3D/hangar_intro_3d.tscn` 后 F6。

WASD 走上左侧楼梯，靠近登机标记，平视飞机按 E／左键。镜头从当前眼睛位置连续接续，先靠近飞机，再移到左后上方观察准备过程，最后移到正后上方追尾位置。插头与电缆脱离、轮挡外移、机械臂依次收回并转向停放、发动机亮起；起落架始终放下。

R 在任何阶段都可重新开始；准备过程中先将服务设备和相机落到安全终态再重载。Esc 释放鼠标。准备完成后飞机仍停放，W 尚不能推进；界面明确说明等待下一阶段接入推进，没有显示一个当前无法使用的 W/RT 提示。

## 本轮运行文件

| 路径（相对 godot_project） | 变更 |
|---|---|
| `场景/机库开场3D/boarding_camera_3d.gd` | 新增：相机分段平滑过渡，0.25 米球形移动检测，完成后交还 SpringArm |
| `场景/机库开场3D/hangar_intro_3d.gd` | 修改：登机即锁定，延后到安全回调自动开始准备；移除 P 门槛；增加停放准备完成状态和相机衔接 |
| `场景/机库开场3D/preflight_3d.gd` | 修改：增加准备进度信号，由同一个时间驱动镜头；服务设备运动函数未改 |
| `场景/机库开场3D/README.md` | 更新操作说明 |

所有 `.tscn`、GLB、贴图、原 `main.tscn`、项目配置、原玩家/画质脚本与机械臂组件均未修改。未操作旧 2D 工程，未新增 stretch。新增进度/报告/验证脚本和视频位于本批次；登记索引、更新 `current/hangar_intro`。

状态现在依次为 `ON_FOOT → BOARDING → PREFLIGHT_CINEMATIC → PREFLIGHT_READY`。最后一个状态表示准备完成且停放，`preflight_ready` 只发出一次。原 `LAUNCH_ASSIST` 和 `FREE_FLIGHT` 仍是留给后续阶段的枚举，当前没有飞行控制器。

## 镜头参数

位置：`godot_project/场景/机库开场3D/boarding_camera_3d.gd` 顶部。该组件运行时创建；停止游戏后在脚本顶部改默认值，再重跑。本批次只验证表中的默认值，修改机位需重验路径碰撞。

| 变量 | 建议值 | 作用与调节方向 |
|---|---:|---|
| approach_end | 0.8 秒 | 从实际玩家视角靠近飞机所用时间，增大更慢 |
| overview_arrival | 3.0 秒 | 到达左后上方观察机位的时刻，增大移动更缓 |
| chase_blend_start | 5.0 秒 | 开始向正后方移镜的时刻 |
| chase_blend_end | 6.5 秒 | 到达追尾机位并交给 SpringArm 的时刻 |
| approach_offset | (−0.45, 1.35, 0) 米 | 相对实际登机目标的位置；X 更负离飞机更远，Y 增大更高 |
| overview_offset | (−6.4, 6.2, −10) 米 | 相对飞机原点的左后上方位置；X 更负更靠左，Y 更大更高，Z 更负更靠后 |
| collision_radius | 0.25 米 | 运镜防穿墙球半径，增大更保守 |

时间顺序保持 `0 < approach_end < overview_arrival ≤ chase_blend_start < chase_blend_end ≤ preflight.duration`。总时长 `preflight_3d.gd` 的 `duration=6.8`；这一阶段建议保持 6.8 秒，不通过缩短时长跳过服务动作。

追尾参数仍在 `hangar_intro_3d.gd` 根节点：`chase_distance=10` 米（增大离机更远）、`chase_height=3.8` 米（增大更俯视）、`chase_look_ahead=3` 米（增大更看向机头前方）、`chase_fov=62` 度（增大视野更广）。最终位置约 `(0,6.2,−10)`。镜头 FOV 从实际步行值平滑变到追尾值，没有首帧硬切。

交互/楼梯参数仍在机库根节点：`interaction_distance=1.8` 米、`boarding_area_size=(1.3,2.2,2.6)` 米、`ramp_landing_length=0.4` 米。其余收线、轮挡、机械臂与发动机旋钮未改，见 [上一批次完整参数表](../../2026-09-12_1355_preflight_repair_v08/reports/delivery.md)。

## 验证与演示

[测试报告](test_report.md)；[连续视频](../previews/automatic_boarding.mp4)。视频由隔离副本中的 Godot 实际渲染，脚本执行上楼、实际点击飞机，之后完全由自动流程接续；没有按 P，也没有跳过准备动作。没有替用户操作 Godot 编辑器。

本阶段完成后停下。下一次“继续”进入阶段 4：按住 W/RT 沿中央路线推进，保持起落架放下，实测整机及追尾镜头通过损坏门口。自由飞行属于再下一阶段。
