# 注册、唯一调用、计时及终态 EP1

## 文件职责与优先级

|记录|权限与职责|
|---|---|
|registration_snapshot|不可变；task/invocation/limits/schema/脚本/输入/runtime SHA、唯一argv、共享marker路径、阶段全集、所有逻辑表定义。无authorized/not_issued动态字段|
|P_authorization|另存不可变文件；显式authorized=true，绑定registration SHA、task、invocation、numeric allowance=1/model=0；本B53没有此文件或生产argv|
|exclusive marker|共享固定路径O_CREAT\|O_EXCL，只能创建一次；先于任何生产worker及几何读取；写task/授权/注册/输入/脚本/runtime/invocation SHA并fsync文件与目录。存在即永久消费一次；部分/空marker也不允许重启|
|progress/cache|非权威，只显示阶段。不得从not_issued或numeric_used=0推出可运行；旧B48文件不倒改|
|numeric result|已执行阶段、未做阶段、首败、表seal/行前缀及计数，状态prepared或failed，不自签外部成功|
|worker receipt|绑定numeric结果及所有seal SHA，包含本进程计时域、完成写入检查；worker退出0只是必要条件|
|supervisor prepared/receipt|绑定worker及前后输入hash、exit、资源、终止/异常；在最终观察到完整退出前不发布completed|
|outer observation|注册的外层包装器同进程观测监督器从启动到退出，覆盖监督器的after-hash/收尾/日志flush/receipt保存；绑定prepared SHA和真实exit。其写盘及最终门也计时|
|P/C最终接受|同时核注册授权、永久marker、完整结果与两个receipt、外层日志/exit/计时；任何文件缺失、冲突、未完、超时均不成功。它是只读验收，不是再执行机会|

快照不等于实际状态，授权不等于已执行完成。优先级不是“挑最好看的文件”：marker证明额度已经消费；任意有效失败或缺证据否定成功；终态只有全集一致才可接受。旧注册即使仍not_issued也没有释放新marker的权力。marker目录缺失、磁盘恢复或手工删除痕迹均转indeterminate_spent，需要P核独立登记历史；绝不能自动把absence解释成可重跑。仅明确全新授权且历史无消费的首次启动可创建新marker；改task名字也不能绕过P额度。

## 单调状态机

REGISTERED（仅快照）→ AUTHORIZED（固定P文件）→ MARKER_CONSUMED → RUNNING → PREPARED → COMPLETE_PENDING_C，或任意消费后状态→FAILED_SPENT/INDETERMINATE_SPENT。没有RUNNING→REGISTERED边，没有retry/reset操作。marker创建后即使Popen失败也消费；多进程竞争只有O_EXCL赢家可继续，输者不启动任何worker。创建/写盘中断留空marker仍算消费。动态state只从固定证据派生，不能反向覆盖它们。

## 计时域与边界

沿用已冻结macOS CPython3.9.6，不假设跨进程monotonic同原点。每个样本标`process_id + invocation_nonce + clock_owner`域；**减法两端必须来自同一域**。worker自己的entry→收尾是诊断量，监督器自己的launch-before-Popen→观察worker完整退出是1680秒门；包含Python启动、所有正常/异常写证据、close/hash/fsync、receipt和stdout flush。不能用worker receipt时间戳减监督起点。各域的duration可以比较同一上限，不能拼原始时间戳。

注册外层观察器J自entry起用自身钟覆盖输入/脚本/runtime核对、授权检查、marker消费、监督器S与workerW、全部收尾及最终提交。S从entry起在同域计时，1740秒为早停边界，J在自身钟也对S整个生命周期施加1740上限；总体J≤1800。S对W的1680秒计时必须在S同一进程内。J持续以0.1秒采样整个owned tree（含自己、S、W和收尾进程），≥6GiB立即资源失败/停止，8GiB为总体不可宣称超越的外层限额；采样间瞬时峰值未知，不能保证硬内存钳制。

J独立于S/W，因而S正在hash/阻塞写盘也能被观察和终止；S不能以阻塞收尾期间停止采样取得成功。若J自身阻塞，外部journal/调用宿主的300或1800秒超时可以判失败，但不宣称OS有硬实时保证。超时或观测缺失时只允许失败/未知。

事件顺序：J计时开始→读取/核固定绑定→O_EXCL marker并持久化→S启动→S在自己的计时域记录W启动前点→W执行/写表→W关闭全部表并hash、写numeric prepared、worker receipt、退出→S观察退出并核1680→S流读after-input、核全部stage/receipt/hash链、写supervisor prepared/receipt、flush/退出→J观察S退出并核完整S生命周期/所有异常→J核prepared SHA和自己的elapsed、写outer observation/最终提交记录→J最后同域计时检查并退出；外层journal/调用返回码必须是0。原30分钟和预算不因新层级增加；任何阶段慢均占原总额。

**最后写文件不能证明自身写完后的时刻。** 所以所有落盘“prepared/候选完成”都不是单独足够的成功凭证。J最终写盘后检查+非零超时退出，外层实际返回码/正常结束日志是额外必需证据；若系统在写完completed候选后被杀或没有正常exit观察，则不能成功。J在写失败receipt时再超时也无需循环改写，保留已写文件并以非零/缺exit否决。外部日志本身的永久存储/事后验收不是第二次数值执行；日志持久化无法确认则保持indeterminate。不存在靠同一receipt无限自证最后一纳秒的说法。

未来正式实现应将outer observation及真实返回码由既有journal包装器或新增登记的只负责监控的适配层固定绑定，输入/脚本/runtime必须先再审。B53只提供协议和gate fixture，**没有实现或验证这个生产三进程生命周期**。

## 失败优先级与清理

同一监督域用递增事件序号记录首次观察，不跨进程原始时间戳排序。数学/资源首败一旦收到即锁定；后续关闭/监控异常另列，不能把它覆盖成成功。若收尾先失败且无法验证worker首败文件，则保留可验证first_observed_event，原数学原因unknown，不能编造先后。

成功否决强度：绑定/授权/marker冲突、监控或收尾异常、未清除owned子孙、任何超限、非零exit、数学失败、未完成阶段/缺表/未闭树均足以否决；报告保留所有原因及观察序号，资源原因不伪装成几何反例。前后hash读不到本身也失败，不以空列表代替未知。

仅对本调用创建的会话/进程组发TERM，2秒后仍存活则KILL，最多再等2秒；再次失败标cleanup_incomplete，无成功且不等待无限久。PID需联合启动身份/父关系避免误伤复用PID；逃出owned组/成员归属无法确认即监控失败，不扫描/终止用户其它进程。任何监控命令超时/非数值RSS/采样缺失/异常均停，不把未知当0。1740→1800余量为停止/证据保存预留，不保证OS在60秒内完成。

本轮合成覆盖的是状态/数值gate、标签域禁止交叉相减、实际小marker独占、部分尾文件保留；未注入真实OS crash/fsync failure、PID复用、逃逸子进程或真实超时。列入未来实现独立检查义务，不能写已通过。
