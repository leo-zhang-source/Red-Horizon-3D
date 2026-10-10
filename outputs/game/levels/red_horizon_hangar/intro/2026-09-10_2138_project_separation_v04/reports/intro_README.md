# Red Horizon 3D 机库开场

正式游戏名称：**Red Horizon 3D**。正式工程是本目录上两级的 `project.godot`，位于 Red Horizon 3D 根目录的 `godot_project/`。

本功能已从旧“一号游戏”迁回本工程。不要再打开旧游戏查看机库更新，不存在跨游戏跳转。完整约定见项目根目录 `docs/PROJECT_BOUNDARIES.md`。

## 运行

在 Red Horizon 3D 工程按 F5／运行项目 ▶，直接进入 v11 机库。

- WASD 移动，鼠标转向，Shift 快走。
- 沿左侧维修楼梯上平台，靠近并面向飞机，出现提示后按 E／左键登机。
- Esc 释放鼠标，R 重新开始。
- 按 Esc 后点击“机械臂演示”，进入本游戏保留的机械臂自动循环与火花演示；再次运行项目回到登机原型。

当前完成第二阶段：上楼与登机交互。登机后停在确认画面，起飞准备和飞行等待下一阶段。

## 文件与可调参数

`hangar_intro_3d.tscn` 为主场景，`hangar_intro_3d.gd` 组织流程。

| 文件／变量 | 建议值 | 作用 |
|---|---|---|
| `hangar_intro_3d.gd` / `ambient_energy` | 0.55 | 整体环境亮度 |
| 同上 / `inspection_light_energy` | 1.0 | 机库灯亮度 |
| 同上 / `interaction_distance` | 1.8 米 | 登机最大距离 |
| 同上 / `ramp_landing_length` | 0.4 米 | 楼梯顶部平缓衔接 |
| 同上 / `boarding_area_size` | (1.1, 2.2, 1.8) 米 | 登机区域尺寸 |
| `ground_player_3d.gd` / `walk_speed` | 3.2 | 步行速度 |
| 同上 / `sprint_speed` | 5.0 | 快走速度 |
| 同上 / `mouse_sensitivity` | 0.002 | 转头灵敏度 |
| 同上 / `eye_height` | 1.62 米 | 眼睛高度，改后需重测登机距离 |

增加速度、亮度或灵敏度会相应加快、变亮或转头更快。距离调小需要靠近飞机。

正式资源为 `art/Red_Horizon_ARES07_v11_gameplay.glb`，测量数据为 `data/v11_reference.json`、`data/stage2_layout_v11.json`，碰撞为 `data/collisions_v11/`。旧 v06 资源仅保留，不被当前主场景使用。
