# Godot 机械臂正式接入

完成日期：2026-09-09。环境：Godot 4.6.3，使用项目已有、此前验证通过的独立 v09 GLB。

已创建可复用 `robot_arm.tscn`、`AresRobotArm` 调用组件及 `hangar_with_robot.tscn` 正式运行入口。任务期间其他项目工作将机库由 v10 更新到 v11，并重写了配置；本次保留更新，重新接入并验证了 v11。相对于更新后的 v11，项目配置仅修改默认主场景，`main.tscn` 哈希保持不变。原灯光、机库、玩家和 GLB 保留。隐藏 95 个旧机械臂网格，启动时重建不含旧机械臂的环境碰撞。

- [完整调用说明](../../../../../../../godot_project/robot_arm/README.md)
- [可复用机械臂场景](../../../../../../../godot_project/robot_arm/robot_arm.tscn)
- [正式启动场景](../../../../../../../godot_project/robot_arm/hangar_with_robot.tscn)
- [27 项验证结果](../data/integration_validation.json)
- [文件哈希与保留检查](../data/delivery_manifest.json)
- [最新 v11 正式场景实际渲染](../renders/preview/godot_integrated_contact_v11.png)

四段动作、暂停恢复、组合播放、中断、复位、多实例隔离和快捷键通过；与 Blender 参考的最大位置偏差约 0.000002092 米。默认入口启动及 Metal/Forward+ 图形检查通过，最终日志无脚本或运行错误。

调用方式：获取 `robot_arm` 分组中的 `AresRobotArm` 实例后调用 `play_full()`，其余 API 见调用说明。运行窗口中 F5–F8 分别播放展开、工作、折回、完整演示；F9 暂停恢复，F10 复位，F11 连续组合。

边界：直接切换动作从片段起点开始，不额外生成过渡；本次未新增运动机械臂的动态物理碰撞或特效。环境碰撞重建仅在加载时执行，v11 无渲染测试约 0.31 秒，图形运行约 1.94 秒。后续机库生成器若重写启动入口，应重新指定包装场景。

本批次 `scripts` 保存实际交付脚本与场景快照；运行文件位于 Godot 项目的 `robot_arm` 目录。
