# ARES-07 机械臂动画调用

已接入 Godot 4.6.3，并针对 v11 机库复测。项目默认运行入口是 `res://robot_arm/hangar_with_robot.tscn`，内部实例化原 `res://main.tscn`，保留其机库、灯光、玩家和画质控制。

**主场景加载后自动播放完整动画，播完间隔 10 秒再次播放。** 完整动作保留 12 秒，因此两次开始相隔约 22 秒，不会在第 10 秒打断折回。无需按键。已在运行的旧游戏需要停止后重新运行项目，以加载修改。

在完整动作第 5 秒、第 7 秒，工具与发动机接触处喷发橙黄色火花并短暂照亮附近表面。工作循环的接触事件在第 1 秒、第 3 秒。粒子由工具骨骼挂点发射，离开挂点后保留在世界空间自然下落、消散。

## 在游戏中直接操作

手动操作时先让游戏窗口获得键盘焦点。Mac 推荐使用键盘上方数字键 1–7，无需 Fn；原功能键仍保留。

| 按键 | 动作 |
|---|---|
| 1 / F5 | 展开，3 秒 |
| 2 / F6 | 工作循环，每轮 4 秒 |
| 3 / F7 | 折回，3 秒 |
| 4 / F8 | 完整演示，12 秒 |
| 5 / F9 | 暂停/恢复；空闲时开始完整演示 |
| 6 / F10 | 停止并恢复折叠 Rest Pose，重新等待 10 秒 |
| 7 / F11 | 展开 → 工作三轮 → 折回 |

原玩家移动、跳跃及 F1/F2 画质按键保持可用。独立组件默认不开启快捷键，正式机库实例开启。

## 从任意游戏脚本调用

场景进入树且机械臂 `_ready()` 完成后，通过分组获取当前实例。场景切换后重新获取，不要保留已经释放的节点引用。

```gdscript
var arm := get_tree().get_first_node_in_group("robot_arm") as AresRobotArm
if is_instance_valid(arm):
	arm.play_full()
```

按需要单独选择以下调用，不要一次依次执行全部示例：

```gdscript
arm.deploy()              # 展开
arm.work_loop()           # 持续工作
arm.retract()             # 折回
arm.play_full()           # 完整演示
arm.play_sequence(3)      # 展开、工作三轮、折回并复位
arm.pause()               # 保留当前时间和姿态
arm.resume()              # 仅恢复已暂停的动作
arm.toggle_pause()        # 与 F9 相同
arm.reset_folded()        # 停止，取消组合，恢复静置姿态
arm.set_auto_repeat(false) # 关闭自动重播；不打断当前动画
arm.set_auto_repeat(true)  # 启用自动重播，空闲时等待 10 秒后播放
```

也可以按原始名称调用 `play_clip(name)`。有效名称如下；返回 `true` 表示接受，未知名称返回 `false` 且不打断现有动作。

- `Robot_Deploy_OneShot`
- `Robot_Work_Loop`
- `Robot_Retract_OneShot`
- `Robot_Maintenance_Full_OneShot`

新动作调用立即取消旧组合并从该片段起点播放；不会自动规划从任意中间姿态到新片段起点的过渡。需要连续完整流程时用 `play_sequence()` 或 `play_full()`。`play_sequence()` 的工作次数范围为 0–100。

## 在其他场景复用

拖入 `res://robot_arm/robot_arm.tscn`，或动态实例化：

```gdscript
const ROBOT_SCENE = preload("res://robot_arm/robot_arm.tscn")

func spawn_robot() -> void:
	var arm := ROBOT_SCENE.instantiate() as AresRobotArm
	add_child(arm)
	arm.play_sequence(3)
```

每个实例独立拥有动画资源，工作循环设置不会串到另一个实例。多机械臂时保存各自的节点引用；`get_first_node_in_group()` 只取得第一台。

导入网格保留原机库坐标，底座位于组件局部约 `(6.8, 0, -3.7)`，不是组件原点。当前机库实例使用单位变换。移到其他位置或旋转时应计入此偏移，并重新检查接触点和周围障碍物。

可连接 `clip_finished(clip: StringName)`、`sequence_finished` 和 `contact_sparks_emitted` 信号。工作无限循环不会逐轮发出一次性完成信号。`arm.contact_socket` 绑定 `SOCKET_FX_EngineContact`，其下已有 `ContactSparks` 粒子与 `ContactFlash` 灯光。`sparks_enabled = false` 可关闭后续火花触发。接触由已验证动作中的定时事件触发，不是任意场景的实时碰撞检测；移动机械臂或飞机后需重新校准。

## 正式场景整合方式

`hangar_with_robot.gd` 在启动时隐藏原场景 95 个 `Robot_*` 网格，并挂载动画版机械臂。它按当前机库网格重建一次世界静态碰撞，剔除旧机械臂，避免看不见的旧手臂仍阻挡玩家。当前保留 291748 个环境碰撞三角形。该步骤只在加载时执行；本机无渲染测试约 0.3–0.7 秒，首次图形运行约 4.5 秒。

运动机械臂当前是骨骼动画资产，未增加随骨骼移动的物理碰撞体或玩家推挤逻辑。原始 GLB、原场景文件和磁盘上的原碰撞资源均保留。机库后续重新生成时，包装场景会继续读取 `main.tscn`；若生成器重写了项目启动入口，请重新选择 `hangar_with_robot.tscn` 为主场景。若 `Robot_*` 命名或主场景节点结构变动，应同步调整整合脚本并复测。

## 验证

自动播放验证覆盖主场景首次播放、完整 12 秒不打断、10 秒等待、第二轮重播、两轮接触事件、工作循环重复火花、暂停及关闭自动重播。实际 Metal/Forward+ 渲染确认接触处可见火花。

`validate_integration.gd` 覆盖 27 项检查：四段动画名与时长、循环、暂停恢复、组合、中断、复位、非法调用、多实例隔离、快捷键、旧模型隐藏、环境碰撞及与 Blender 骨骼参考的世界坐标对比。最大位置偏差约 0.000002092 米。实际 Metal/Forward+ 图形运行另完成接触姿态截图。

运行验证：在 Godot 项目路径使用 `Godot --headless --path <项目目录> --script res://robot_arm/validate_integration.gd`。除退出码外，还应检查日志没有 `SCRIPT ERROR` / `ERROR`，且存在 `INTEGRATION_TEST_RESULT` 与空 `failures`。
