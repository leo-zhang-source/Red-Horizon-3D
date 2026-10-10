# B41 执行计划

1. 读取AGENTS、错误经验、P22/A1918/C1913及B40固定合同/schema。已知批准可以直接实施代码；不用再出设计审批轮。
2. 本批隔离实现exact_math、atlas、qualify、represent、check_representation、evidence、worker、supervisor。静态软件控制仅用手写已知有理数/代数例子，不读取生产geometry、不构造生产候选或局部探针。
3. 写入可机读schema增补、预期M规范及版本SHA、参数/输入/对象清单、资源/退出行为。通过project_journal做AST/哈希/静态依赖和代数控制；普通接线错误冻结前修复，留失败日志。
4. 固定registration_request交P，P复核后写本批data/p_execution_authorization.json：task、registration_sha256、authorized=true及P依据。P随后明确放行这一次登记argv。未有该文件及消息不得执行worker。
5. 经project_journal运行唯一run_bounded；不可覆盖的execution_started.json只允许一次。独立supervisor仅启动本任务一个新进程组worker，监控进程树RSS/时间，超限或测量失败只终止自己组。worker在首目标/表示/证明/资源/异常失败时写exact witness和已完成/未完成表，不改参数重试。
6. 固定实际result、证据块哈希、代码/输入/参数、资源采样与首失败包；输入前后复核。若资源终止阻断worker写末尾文件，supervisor结果明确这种中断，不推断geometry结论。P核包登记转C独立检查，C→P/A决定后续。没有模型/渲染步骤。

恢复从registration或final_handoff、state、SPEC、PLAN、EXPECTED_M和reference_manifest重新核磁盘。启动marker存在即不能复跑；无结果不等于免费重试。旧B37/B39/B40只读，当前proposal不替换已验收模型。每次失败新日志和journal error；最终索引由P同步。
