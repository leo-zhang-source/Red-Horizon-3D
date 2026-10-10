# v08 撤回完成记录

用户明确要求删除之前改的内容。结合当前对话，撤回对象为v08越过方案确认所生成的模型候选、渲染图和制作脚本；v06/v07原输入与流程纠正保留。

已从原位置移走3个目录、48个文件、45,015,298字节。目标是项目统一隔离批次`.cleanup_quarantine/2026-10-06_232738/`，按既有规则保留至少30天。没有永久删除，未修改自动清理策略。

原路径：`outputs/art/assets/mantis_lux/2026-10-06_2216_propulsion_rework_v08/{workfiles,renders,scripts}`。

保留：v08 reports/data/logs仅作为错误与历史证据；旧state中的候选路径和next_action属于撤回前记录，不是当前执行入口。当前模型基线仍为v06；v07只读参考不变。

[撤回收据](../data/withdrawal.json)记录完整数量和manifest路径；隔离内容的目录SHA-256与移动前一致。项目restore命令已做无写入预演，见本批次logs/03_restore_dry_run.log。未执行恢复。

若用户以后要求恢复，可从项目根目录执行：

```sh
python3 tools/project_cleanup.py restore 2026-10-06_232738 --apply
```

本轮不恢复、不继续修复v08。已修正的项目流程、skill分层和阶段检查继续生效。
