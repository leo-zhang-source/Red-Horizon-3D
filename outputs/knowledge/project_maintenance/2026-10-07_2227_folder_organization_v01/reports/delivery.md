# 文件夹整理记录

- 将原先散放在 `outputs/` 顶层的 `2026-09-09_1642_robot_mac_controls_v01`，整体移至 `outputs/game/levels/red_horizon_hangar/robot_arm/`，与相邻的机械臂 Godot 集成批次归在一起。
- 原批次内 8 个文件及内部目录结构保持不变；迁移前后的 SHA-256 一致，详见 `data/move_manifest.json` 和 `logs/01_move.log`。
- 未删除文件，未移动正式 `godot_project/`、`current/` 或 `.cleanup_quarantine/`。`godot_project/project.godot`、`godot_project/main.tscn` 和根目录 `README.md` 的哈希保持一致。
- 旧批次备份、历史扫描记录中的原路径是当时的事实记录，保留原文；当前可点击的项目索引由 `tools/rebuild_project_index.py` 更新。
- 重建后 `outputs/` 顶层仅有 `art/`、`game/`、`knowledge/`；80 个批次的目录与项目索引一致，迁移批次的主产物链接存在，`current/` 快捷入口无失效项。见 `logs/03_rebuild_index.log`、`logs/04_index_audit.log`。
