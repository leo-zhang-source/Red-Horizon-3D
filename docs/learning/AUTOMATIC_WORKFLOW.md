# 自动错误记录与经验积累

适用项目只有 **Red Horizon 3D**。不读取或修改“一号游戏”。

## 已运行的三层流程

1. **运行时即时捕获。** Godot 的 `ProjectErrorCapture` 自动加载组件接收引擎错误／警告，写入 `user://logs/runtime_errors.md` 和同目录 JSONL 原始事件。Mac 默认位置为 `~/Library/Application Support/Godot/app_userdata/Red Horizon 3D/logs/`。同一运行中的同类事件去重，不往游戏界面弹出技术信息。
2. **验证命令自动留档。** 用 `python3 tools/project_journal.py run --log <本批次新日志路径> -- <命令及参数>` 执行检查。标准输出和错误完整保留；失败退出及日志中的错误／警告自动追加到本目录 `ERROR_LOG.md`。日志使用新路径，绝不覆盖上次失败证据。默认超时 300 秒，可用 `--timeout` 调整。

   母舰的直接Blender命令另外经过外层任务检查：读取 `config/blender_workflow_control.json`，方案阶段不启动建模。已派发任务用 `--blender-task <任务ID>` 引用，不把该参数当新授权；核对真实方案/直接实施依据、角色、范围版本、命令及脚本/输入哈希。普通命令、Godot和其他资产沿用原行为。此检查是项目派工边界，不是建模skill的技术步骤；不覆盖绕过journal的任意间接执行，禁止通过换入口绕过。
3. **定时自动归档。** 截至 2026-09-14，Codex 中现有任务 `red-horizon-3d` 已启用，当前配置为每天上午 09:00 执行一次：执行 `sync`，读取本游戏运行日志、检查新完成批次的报告和验证结果，将有证据的经验追加到 `LESSONS.md`。没有新事件时保持安静；只在出现实质性错误、归档失败或需要处理的问题时通知。自动归档只维护文档，不能自行推进开发阶段或修改游戏。

自动任务依赖 Codex 调度和本机文件访问可用；Godot 即时写本地 MD 不依赖定时任务。程序启动前的解析失败可能早于自动加载组件，后续同步通过引擎 `godot*.log` 补收；命令行检查由验证包装器补收。视觉错误、主观体验问题和未产生引擎错误的逻辑错误不能保证被日志自动发现，必须通过检查或用户反馈记入。

## 每次开发必须执行

- 开始：阅读 `ERROR_LOG.md`、`LESSONS.md`、项目边界；记录当前工程、F5 入口、模型来源、受保护文件哈希。
- 遇错：保留失败日志，用 `record --kind error` 记录现象和证据；根因不确定就写“待核实”。不要等到最后只留下成功日志。
- 修复：追加修复结果与回归证据，不抹除最初失败。没有产生新错误不等于原问题已解决。
- 完成：登记批次、运行 `sync`，再用 `record --kind lesson` 记录有证据的经验和适用条件。登记完成只会自动生成“完成事实”，不得自动编造经验或声称全项目完成。
- 交付：明确本阶段完成内容、已验证和未验证内容，然后按用户规定停在阶段边界。

## 常用命令

在 Red Horizon 3D 根目录执行：

```sh
python3 tools/project_journal.py sync
python3 tools/project_journal.py record --kind error --title '问题标题' --detail '现象、影响和已知原因' --evidence '本批次日志或验证文件' --status '待核实'
python3 tools/project_journal.py record --kind lesson --title '经验标题' --detail '做法、依据和适用范围' --evidence '验证或交付报告' --status '已核实'
```

`state.json` 保存去重编号和已读取批次，`journal.lock` 用于避免同时写入冲突。MD 追加旧记录，修正结论时新增记录并引用原编号。过去所有批次不在首次启用时全部倒灌；本次退化事件与经验已经专门录入。

## 防止本次问题再次发生

正式机库被独立原型替换的事故已经写入错误档案。以后不能把“模型版本正确”“脚本没有报错”“精确瞄准的自动测试通过”当作整个游戏可用的证据。

必须保留并验证：正式灯光／环境／画质、原玩家移动和跳跃、F5 入口、平视登机、点击飞机、距离和遮挡拒绝、机械臂动画与火花。新增阶段前先跑已完成阶段的回归；失败则先修复，不以继续新功能掩盖退化。

日志实现依据：[Godot 4.6 Logger 官方文档](https://docs.godotengine.org/en/4.6/classes/class_logger.html)。错误回调可能来自其他线程，所以先用互斥锁入队，再在主线程写文件；回调内不再次输出错误，以免递归。

## 2026-09-14 续接核对

9 月 11 日截图中的中断属于历史进度。目前运行时捕获组件已注册，验证包装器、同步去重和错误／经验 MD 均已存在；本次 `sync` 返回 `added: []`。当前定时任务为每日 09:00，并非截图中的每小时；本次只同步说明，没有更改调度配置。任务仍只归档，开发阶段需在用户工作请求中推进。

机库阶段 3–5 已有后续实现与回归记录，运行方式见 [机库进度](../HANGAR_INTRO_PROGRESS.md)；阶段 6 独立测试场见 [战斗计划](../STAGE6_COMBAT_PLAN.md)。这些历史结果不代表本次重新完成了实机体验验收。

## 2026-10-09 journal update

Commands now run outside the shared metadata lock. Completion reloads and merges the current state. Exclusive logs, Blender preflight, default timeout (300 seconds), and project-root command execution remain. Relative store/log paths still use the caller directory. Timeout or interruption sends TERM and, if needed, KILL to the command process group with bounded waits. Operation receipts live under store/operations. Unknown exit leaves a blocking marker: verify its receipt and actual remaining processes before recovery; do not remove it merely to retry. A completed leader also triggers a check for remaining group members.

This is not a machine-wide resource scheduler or hard permissions boundary. Model work still requires P dispatch, existing resource budgets and control approval. See [delivery and independent evidence](../../outputs/knowledge/blender_workflow/2026-10-09_2305_workflow_runtime_v02/reports/DELIVERY.md).
