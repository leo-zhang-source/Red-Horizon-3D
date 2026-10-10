# 可恢复执行

输入冻结在 backups/source_blockout_v01.blend，源哈希见 data/input_manifest.json。所有脚本通过自身路径查找含 AGENTS.md 的项目根；不访问游戏运行时来建模。

1. 在 Blender 5.2.1 LTS 中后台执行 scripts/build_v02.py，生成 workfiles/mantis_v02_candidate.blend；每次从冻结源重建，不累积副本。
2. 用该候选打开后执行 scripts/check_v02.py -- <新的检查后缀>，检查真实求值几何；data/check_<后缀>.json 必须 passed=true。
3. 用候选执行 scripts/render_v02.py -- <新的图片子目录> hero front entry laser mission maps cargo hangar top rear；人工实际查看全部图片。屋顶隐藏仅发生在渲染进程中，不回存到模型。
4. 结构与视觉通过本阶段后保存检查点，再重新打开检查点执行 check_v02.py；在检查点执行 export_asset.py，再执行 check_export.py 重新导入并检查 GLB。
5. 执行 make_review.py 生成审阅页；当前页面指向 r2 图片。后续修订必须新批次，不覆盖本批次及 v01。

上述命令均须通过 tools/project_journal.py run --log <新的日志路径> -- <命令>。不能仅根据 Blender 进程退出码判断成功，必须读取检查 JSON 和输出日志。当前检查只针对粗模与交换格式，不代表在 Godot 内的碰撞、任务、动画或真人操控已验收。
