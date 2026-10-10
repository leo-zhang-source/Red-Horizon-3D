# P24监督器同范围静态修复

P审查原注册请求3d7c431e…，认可源域/真实接口面积/真实采样外部三项及source+.008的独立表示区间，但指出ps整数行只有1或2列会触发未捕获IndexError，可能留下worker。尚无生产执行。保留原run_stage_sequence.py与registration_front_checks.json不变；新版本r2只修监督/证据，不改三个几何脚本、判据、输入或预算。

新supervisor_support.parse_ps逐非空行检查恰3列、整数及非负RSS/有效pid；否则明确RSS不可用。监督器捕获意外异常及TERM/INT信号，finally清理本次start_new_session创建的唯一工作进程组。仅对其PID组TERM，3秒后仍存活则KILL，不触碰其他任务。监督阶段有300秒/整组1200秒/3GiB约束不变，250ms采样，任何资源/监督失败停止后续阶段。

新运行前、正常结束及失败结束均逐文件复核所有绑定输入SHA，保存input_integrity_r2.json的before/after真实列表；差异即不通过。临时输出不列为输入；候选和全部B38/B42/C数据都在绑定集合。无候选写入，无Blender执行。

静态测试只用合成ps文本和假进程对象验证缺列、多列、非整数、非法值、TERM/KILL与无进程路径，不生成生产worker。新的注册请求与日志使用r2/新编号。原请求未获实际执行，生产次数仍0；不算模型或几何修正。
