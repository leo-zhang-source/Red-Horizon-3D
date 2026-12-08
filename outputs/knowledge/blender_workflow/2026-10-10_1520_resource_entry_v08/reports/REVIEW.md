# P51 独立技术复核：失败／未完成

**本轮不通过，真实入口接入已安全回滚。** 已执行的第 1–4 组在同一冻结源码上获得有限行为证据；第 5、6 组未运行。root 的安全恢复只用于撤回安装，不替代第 5 组的完整回滚验证。

复核者 `/root/runtime_review` 与作者分开；依据合同 SHA `30a69223038c1f37e0832e4eb76f8c0cf244d7f61e75262b1cda3fd91204e34d`。T0 为 22:31:45.195498Z，作者初冻为 22:38:04.392800Z。候选源码没有修正；一次工具修正窗口已用，未追加第二次维护或缩短新的候选修正窗口。

阻断来自冻结 backend 的明确静态分支：最终启动事务用 `need(all(sig(p)==a ...))` 检查先前已哈希的输入。输入在此窗口发生身份变化会产生 Rejected，文件消失可产生 OSError。此时任务已 registered/reserved、实际进程仍为 None；异常处理认为 quiescent 与 exited 成立，因异常不是 Unknown/TimeoutError 而记录 cancelled/confirmed，最终移除槽和 stopping 文件，不生成持久 canonical denial。它能拒绝此次启动，但不满足合同对已授权输入损坏／变化后持久 Unknown、跨 store/reopen 拒绝的要求。**这是源代码核对结果，没有执行该极短时间窗口的反例；不能把常规 evidence() 读取损坏的 Unknown 分支当作该分支已通过。**

| 检查组 | 实际结果 | 已用秒 |
|---|---|---:|
| 1 真实 CLI、单 workload 所有者、跨 store 容量 | 20 项通过；真实 PID/PGID/argv 与两个 receipt 一致 | 1.951660542 |
| 2 同 gate 暂停与队列／运行撤销 | 初次 14 项行为过但 observer 超限；同源独立 observer 复验 14 项通过 | 1.120688166 + 0.608728625 |
| 3 请求、trial、argv、日志／输出、timeout 拒绝 | 27 项通过；真实输入损坏原定延后第 6 组，未执行 | 0.824835041 |
| 4 旧日志、非零退出、普通 journal 兼容 | 10 项通过；实际只杀自有 leader 并确认其 child 清理 | 1.219072458 |
| 5 安装／回滚闭环 | **未运行**；只有后来 root 安全恢复 | 0 |
| 6 Unknown、损坏绑定、control/lock、跨 store、旧 SHA | **未运行** | 0 |

第 2 组真实观察了运行中及排队撤销、持 gate 关闭后启动拒绝。reserved 与最终 Popen 之间的精确窗口没有独立捕捉，只核对了再次读取 control SHA 的源代码；不把它标成该窗口的直接实测。

初次 observer 唯一超限为 0.113838917 秒，发生于 workload 已空的末段；同次 backend refresh 最大 0.087274958 秒。复核主线程的大 JSON 操作可能影响同进程采样，这是待验证原因，不证明唯一根因。原 result、日志和原脚本保持不变。root 批准的 22:40:22.705537Z–22:43:22.705537Z 窗口内，采样移到唯一独立 observer 进程，仍按 0.10 秒间隔及 0.20 秒完整 query 门槛，只补跑第 2 组。其原失败和新运行累计 1.729416791 秒，未重置 8 秒组预算。进程间时间戳没有相减。

第 1–4 组有效证据中：采样间隔最大 0.047146375 秒、完整 observer query 0.045840042 秒，采样峰值 6 个 workload 进程／56,144 KiB RSS。实际 backend query 最大 0.047427458 秒、refresh 0.091284833 秒、gate wait/hold 0.058946959/0.020440875 秒。临时实际 control 为 1,273,091 字节，read/parse 最大 0.017617250 秒。均为已执行路径的有限观测，不代表未运行组或任意负载通过。

冻结源码：

- journal：`2026902e5f4cd03f24552b748316c85e81f0da6af12edab0a3cecb7b6771374e`
- backend：`4f5d796c33ed698920c0beef7acb2bdc1e33466a827856c6902d72fed150c28b`
- probe worker：`1722fe76cd8a64c48ba2d7bd0387cabbd09b62362f0a846f78f59d5f55fcfbcf`

root 于 22:44:25.377301Z 恢复了原 journal 与 control 精确字节，正式 `tools/resource_runtime.py` 移至本批备份；候选与 canonical ledger／receipts 保留。独立关闭审计确认四个原始保护文件和全部 11 项合同输入匹配，候选仍同 SHA，所有实际自有 PID／组已退出，canonical 槽为空且无 Unknown denial。恢复没有将任何未知状态伪称退出；本轮没有执行计划中的 Unknown 注入。

成本没有清零：P51 作者 0.024925250 秒，独检含失败 5.724984832 秒，新执行合计 5.749910082 秒；加历史 46.508891223 秒后为 **52.258801305/120 秒**。复核语法准备及关闭审计另列内层维护 0.037632249 秒；外层命令时间不与对应内层重复相加。P51 启动前准备和本轮墙钟单列在 root 激活回执，未用未花预算作为继续修补授权。

最终日志均低于 1 MiB，关闭审计时批次约 3.18 MB。审计明确排除了其自身尚在运行的操作，返回后另行核对 completed/confirmed/exit 0。完整结果、失败、哈希、清理、成本及 root 恢复回执在 `data/review/FINAL_REVIEW_RECEIPT.json` 绑定。

下一次若获独立有界派工，必须先集中统一最终输入复核与异常分类，再补足未执行组和边界证据；本轮不继续。旧生产任务、角色和模型保持暂停，硬身份隔离仍是用户推迟的未验事项。

签署：`/root/runtime_review`，以最终收件中的实际 UTC 时间与报告 SHA 为准。
