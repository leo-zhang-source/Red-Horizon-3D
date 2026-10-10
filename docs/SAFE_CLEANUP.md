# Red Horizon 3D 自动安全清理说明

这套系统用于控制长期项目中的缓存、临时文件和低价值预览数量。它不会永久删除任何文件，也不会把“体积大”等同于“没用”。

## 生命周期

```text
项目文件 → 规则扫描 → .cleanup_quarantine/（保留 30 天）→ macOS 废纸篓
              ↑                ↓
           默认只预览        可用 restore 恢复
```

- `scan` 永远只读。
- `collect` 默认也是演练；只有添加 `--apply` 才会移动文件。
- 实际清理先移动到项目根目录的隐藏隔离区 `.cleanup_quarantine/`，每批都有 `manifest.json`，记录原路径、大小、规则和 SHA-256。
- 隔离满 30 天后，`trash-expired --apply` 只把整批移到 macOS 废纸篓。系统没有永久删除命令。
- 原路径已有新文件时，恢复会报告冲突并跳过，不会覆盖。

## 自动处理范围

| 类别 | 条件 | 默认等待时间 |
|---|---|---:|
| 系统垃圾 | `.DS_Store`、`__pycache__`、`.pyc`、`.pyo` | 立即可隔离 |
| 历史 Godot 缓存 | 仅 `outputs/` 内的 `.godot/`；不碰正式工程 | 7 天 |
| 批次临时目录 | 已登记批次内的 `temp/` | 30 天 |
| 被替代批次的预览 | 状态含 superseded / failed / abandoned，且不是主产物 | 120 天 |
| 普通旧批次预览 | 非当前批次、不是登记主产物 | 180 天 |

以下内容永不自动处理：

- `godot_project/` 正式工程及 `current/` 当前入口；
- 当前入口指向的整个批次；
- `run_registry.json` 登记的所有主产物；
- `models/`、`exports/`、`textures/`、`renders/final/`、`reports/`、`data/`、`logs/`、`scripts/`、`backups/`；
- `/Users/leozhang/一号游戏` 及项目目录之外的任何文件。

100 MiB 以上的大文件和 20 MiB 以上的完全重复文件只会出现在人工复核报告里，不会自动移动。这样可以发现空间大户，同时避免误伤可复现数据和路径依赖。

## 常用命令

在项目根目录运行：

```bash
# 查看本周会处理什么
python3 tools/project_cleanup.py scan

# 连同大文件、完全重复文件一起列出（仍然只读）
python3 tools/project_cleanup.py scan --include-review

# 先演练，再实际移入隔离区
python3 tools/project_cleanup.py collect
python3 tools/project_cleanup.py collect --apply

# 恢复某一批；不加 --apply 时只演练
python3 tools/project_cleanup.py restore YYYY-MM-DD_HHMMSS
python3 tools/project_cleanup.py restore YYYY-MM-DD_HHMMSS --apply

# 把隔离超过 30 天的整批移到 macOS 废纸篓
python3 tools/project_cleanup.py trash-expired --apply
```

调整天数、扩展名或规则时，只修改 [`config/cleanup_policy.json`](../config/cleanup_policy.json)，不要在脚本里散落例外。建议先运行 `validate-policy` 和 `scan`，确认候选后再让定期任务继续。

## 查询与恢复

隔离批次按 `YYYY-MM-DD_HHMMSS` 排列：

```text
.cleanup_quarantine/<batch_id>/
├── manifest.json
└── files/<原项目相对路径>
```

查询某文件为何被移动，打开对应 `manifest.json`，按原相对路径或规则名搜索。30 天后若批次已进入废纸篓，可在 Finder 的“废纸篓/Red Horizon 3D cleanup”中恢复整批，再按 manifest 放回；不要把缺少 manifest 的散文件当作可验证恢复来源。
