# B53 静态与合成验证报告

## 实际执行与资源

命令统一为 `python3 tools/project_journal.py run --timeout 300 --log <本批新日志> -- /Library/Developer/CommandLineTools/usr/bin/python3 -B <本批>/scripts/bounded_check.py <序号> <脚本名>`。完整argv见每条journal调用及对应resource文件。无生产脚本导入、无实际几何文件读取、无真实全表重新编码、无新增跨进程clock探针。

|日志/脚本|结果|同进程观察子进程完整退出并关闭日志|采样进程树峰值|
|---|---|---:|---:|
|01/static_audit.py|22固定输入匹配；13生产脚本仅AST读取；66表/6调用点|0.221564959秒|32,391,168字节，3次采样|
|02/synthetic_controls.py attempt1|夹具错误，停；旧日志/脚本/输出保留|0.066293167秒|14,548,992字节，1次采样|
|03/synthetic_controls.py attempt2|69项通过，0失败|0.074560291秒|14,630,912字节，1次采样|

三条均无监控异常或强制终止。完整正常收尾后的计时在journal日志JSON的elapsed_after_receipt_save_seconds；resource本身报告through_child_log_close，不能误标为自身写盘后的时间。本轮上限300秒/1GiB，0.05秒采样；采样间瞬时峰值未知。fixture两次合计13,588字节，小于64MiB。本批方案/日志另行固定，不产生大规模测试数据。

解释器为macOS CPython3.9.6，路径 `/Library/Developer/CommandLineTools/usr/bin/python3`，SHA-256 `5c5950c62eee5fd227a67e4bdfcde81c9add59799bba0949635f3d5ba9661c26`。入口脚本实际SHA分别在01/02/03_resource.json；attempt1源码保存于backups。最终原型与所有提交脚本SHA由fixed_handoff绑定。未安装或升级依赖，仅标准库。后续04/05/06为静态整理、冻结、重哈希，无合成或数学生产调用，其资源收据分别保存。

## 夹具失败及修复证据

attempt1把global limit设180，已有预留130，再申请40，总计170并没有超限；它错误期待拒绝。失败编号b9006df241d0、定位814be4566174。attempt2将**合成**global limit改169，使同一请求超过总量而不超过table量；不更改协议或任何生产上限。69项回归通过，修复记录1688ae8701fe。保留原失败产物，没有覆盖重跑日志。

## 哪些事情由什么证明

静态论证：五字段factor/expand互逆、表/scope/行引用及SHA闭合、全树二分集合归纳、2048位/字符串/数组语法界、逐表保守字节需求、不可回退的消费状态。这些论证不证明生产数学谓词成立；哈希链也只证明字节绑定。

合成69项及逐项名称见 `data/validation_matrix.json`、`data/synthetic_results.json`，包括：完整玩具树/明确frontier；缺子、重复节点、孤儿、错误left/right、split/leaf类别及玩具见证；元数据/行hash/序号/重复JSON key/截断；恒同字段重构、2048/2049位边界、转义长字串/长数组/负零/非有限数；精确表量/越1字节/总量跨表/重复逻辑表/拒绝后不续写/部分写不commit/行数门；实际不完整尾文件保存；旧not_issued缓存忽略、缺marker/receipt/终态字段、绑定冲突/二次invocation/非零exit/超时/after-hash失败/监控异常/未清子孙；真实小文件O_EXCL重复marker；同进程时钟标签、跨域/复用PID域/倒退差值。

所谓延迟收尾反例是把最终after-save观察量设为1680/1740/1800边界外，确认不能由此前计算结束早而放行。它不是实际等待1800秒或模拟OS调度。部分写反例包含实际小文件坏尾与抽象ledger；没有实际fsync磁盘故障。clock域是注入的标签，不是声称已经测试Python跨进程epoch。

synthetic_controls安装open audit hook；imports完成后只允许B53内文件读写，禁止subprocess/os.system。记录opened_batch_paths；生产几何打开列表为空。这是本次合成访问证据，不是通用安全沙盒保证。static_audit另只读派工列明文档/清单与13脚本文本；没有递归加载旧清单指向的模型/几何。

## 尚未验证的实现

scope catalog及66表adapter、生产数学叶谓词、前分配有界producer和迭代writer、独立全树checker、完整三进程生命周期/最终提交/OS故障清理、真实规模内存/时间/容量均未实现或未测。本原型部分采用symbolic scope和递归小fixture转换，不能改名作未来生产runner。最终是否可执行仍须C审协议、A定范围、P另登记。原数值0/model0/Blender0/render0，不得写几何通过。
