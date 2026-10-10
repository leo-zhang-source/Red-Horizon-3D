# GitHub 仓库与文件范围

仓库：<https://github.com/leozhang8654/Red-Horizon-3D>。2026-10-09 首次整理；按用户指定建立公开仓库，默认分支为 `main`。本次是文件整理与上传，不推进游戏或 Blender 制作阶段。

## 文件组织

沿用现有项目目录，避免移动文件破坏 Godot 资源路径、Blender 依赖和已登记证据。

| 路径 | 上传内容 |
| --- | --- |
| `godot_project/` | 完整运行工程、脚本、场景、资源，以及 `.uid` 和 `.import` 导入配置 |
| `outputs/art/` | 已保存的模型／阶段检查点、导出文件、贴图、正式和概念图、报告、脚本及精简后的数据 |
| `outputs/game/` | 关卡与系统迭代的脚本、说明、导出资源和数据 |
| `outputs/knowledge/` | 流程、设计、研究及维护批次 |
| `docs/` | 当前进度、规范、项目索引和错误／经验记录 |
| `tools/`、`config/` | 项目维护脚本与现行控制配置 |
| `current/` | 指向当前工程或批次的相对符号链接 |

历史模型和报告保留原有阶段及验收状态；出现在仓库中不表示已经最终验收。母舰制作的暂停状态保持不变。

## 留在本机的内容

`.gitignore` 排除以下内容，不删除本地文件：

- Godot `.godot/` 导入缓存、系统文件、Python 缓存、清理隔离目录。
- 历史批次中的 `temp/`、`backups/`、`workfiles/` 和重复 `godot_project/`、`godot/` 工程快照。
- 运行与工具日志、预览／对比渲染、录屏视频和 Blender 自动备份。
- 首次盘点中大于 8 MiB 的历史 JSON／JSONL 原始诊断转储，逐路径列在 `.gitignore` 中；此规则不排除当前游戏资源。
- 本机日志同步偏移状态、锁文件、密钥和导出凭据。

因此仓库是整理后的工程与开发资料归档，不是本机目录的逐字节备份。历史报告、批次索引和控制配置可能引用这些本机保留文件；它们仍描述原始工作现场，不能据此认为一次克隆可重跑全部历史建模任务。索引中的历史规模也包含未上传资料。当前游戏运行依赖全部位于正式 `godot_project/` 中，与旧 2D 工程无运行依赖。

## 克隆和继续提交

模型、引擎二进制资源、贴图、字体、音频等由 `.gitattributes` 交给 Git LFS 管理。

```sh
git lfs install
git clone https://github.com/leozhang8654/Red-Horizon-3D.git
cd Red-Horizon-3D
git lfs pull
```

导入 `godot_project/project.godot`。首次导入会重建缓存。Mac 使用 F5／fn + F5 运行主流程；独立战斗场景使用 F6／fn + F6。详见根目录 README 和对应进度文档。

后续提交前查看 `git status` 和差异，确认没有工作候选、凭据或无关资料；正常提交会自动上传新增 LFS 对象。若要调整上传范围，先审查再修改 `.gitignore`，不要直接强制添加整个忽略目录。

首次上传后已从 GitHub 独立克隆，Git 与 Git LFS 完整性检查通过，732 份正式工程文件与上传前 SHA-256 一致；Mac 上 Godot 4.6.3 首次无图形编辑器导入无错误／警告。详细核验记录位于 `outputs/knowledge/project_maintenance/2026-10-09_1945_github_initial_upload_v01/`。本次不声明玩家体验、画面、帧率或 Windows 实机验收通过，也不发布可执行安装包。

大文件规则参考：[GitHub 大文件说明](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)、[Git LFS 说明](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage)。
