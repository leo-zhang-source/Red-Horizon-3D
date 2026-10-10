# 游戏工程分离

Red Horizon 3D 与之前的“一号游戏”是两个独立游戏。

- 正式 3D 工程：`godot_project/project.godot`，默认启动 v11 机库上楼和登机流程。
- 旧 2D 工程：`/Users/leozhang/一号游戏/project.godot`，已恢复原 `main.tscn`。
- 3D 开场目录已连同资源和伴随文件迁回自己的工程，旧位置不保留运行副本；迁移前内容完整备份，没有永久删除文件。
- 已移除跨游戏跳转，保留本游戏内的机械臂演示入口。原机械臂自动播放和火花脚本未修改。
- 两边的 AGENTS.md、Red Horizon 3D README.md、docs/PROJECT_BOUNDARIES.md 已写明名称、正式路径、默认场景、禁止混用的规则。
- 历史批次保持原文；本报告和边界文档取代此前错误的“一号游戏运行 3D”操作说明。

## 验证

结果见本批次 `data/separation_validation.json`、`data/stage2_validation.json` 和 `logs/`。测试包括资源导入、Red Horizon 3D 下的连续步行与登机 23 项检查，以及两个游戏分别启动。没有代替用户操作 Godot 编辑器。

本次没有进入第三阶段起飞制作。
