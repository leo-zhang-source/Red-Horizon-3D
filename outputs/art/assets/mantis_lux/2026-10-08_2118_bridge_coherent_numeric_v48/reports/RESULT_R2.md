# B48 R2 唯一执行结果：证据单表容量首败

P29已批准并实际执行一次。worker及journal退出1；没有重试、没有修改已运行代码，也未压缩/删除原证据后续跑。本次额度1/1已用，旧B41也保持1/1；model/Blender/render均0。结论为`RESOURCE_STOP / evidence_size_limit`，不是几何反例或设计不可行证明。

执行依据为R2 `data/registration_request.json` SHA `605884723e3f7ad99f191d8acd9b9bfc1f631c9810686f3e187ea39237da533f`及P授权。实际命令严格使用该argv、requested_log和journal timeout1775，日志在`workfiles/registration_r2/logs/10_single_numeric_execution.log`。B48根共享`data/execution_started.json`已创建。

## 首败及完成边界

首败phase=`bridge_parameter_arrangement`，表`parameter_segment_pair_coverage`。

|指标|实际|
|---|---:|
|触发前该表字节|268,434,340|
|单文件上限|268,435,456（256 MiB）|
|剩余空间|1,116字节|
|已保存完整记录|220,140|
|已预占尝试记录数|220,141|
|全部9块证据合计|287,446,998字节|
|该表最大完整行|54,105字节|

下一条写入在容量检查处被拒绝，计数包含该次预占，落盘记录不包含它。9块文件均SHA和字节数匹配、JSONL行可解析且完整结束；这只证明证据前缀完整，不能把不完整配对树当全覆盖证书。

完整完成的唯一阶段是`fixed_inventory_and_derived_references`：3863原源记录、87声明、3878派生参考、1840桥plane审计及输入推导expected_M。已有2个P图和18条侧链中间记录，但参数安排尚未完成。h/W/Q、保护折边推导、全桥独立域检查、四板源资格、有限K*及存储、全角色误差/上下关系、拓扑、三维交/包含、内部接口、12足承载/距离全部未完成。完整28项未执行清单原样在numeric_result及result_integrity_r2.json，未提升任何候选为模型版本。

## 记录膨胀的只读核查

该表记录类型为split_left 45,666、split_right 64,410、self_diagonal_or_reversed 43,168、tested 30,905、excluded 35,991。实际计算器的叶计数为30,906，最后一次没有对应落盘记录。

逐行重新编码键和值、**不计字段间逗号**的字节统计：

|每行字段|累计字节|不同值数量|
|---|---:|---:|
|authoritative_inputs|154,978,560|1|
|input_path|26,857,080|1|
|input_sha256|17,831,340|1|
|json_pointer|3,742,380|1|
|status|11,887,560|1|

五项合计215,296,920字节，占实际文件约80.2047%。left/right叶集合字段另占4,284,453与5,097,053字节。由此可确认此次流式格式每行重复完整来源/状态元数据，单表容量先耗尽；不能由此推断删字段或另种表示必能完成全桥。此次没有改证据格式、减少要求或追加实际调用。

## 资源与终态

监督器**同一进程**中记录启动→观察worker退出上界18.593763125秒，最终正常保存后记录整体18.859170583秒。151次、间隔0.1秒的进程树RSS采样峰值92,946,432字节（约88.64 MiB，包含监督器）；采样间瞬时峰值未知。无RSS/墙时预停、无监控异常、无强制终止事件。不是时间或内存不足造成此次首败。

380执行绑定前后未变，数值结果→worker_finalization、监督结果→supervisor_finished两个SHA链都通过收尾只读核验。worker_finalization为worker_failed，supervisor_result为not_completed；终态核对因为worker首败、数值状态及阶段未齐而不通过，没有误报completed。日志错误编号9a6ea902740b。

## 必须保留的计时实现限制

事后发现R2把监督器的monotonic起点传给worker，并用worker自身monotonic值相减。冻结环境是macOS Python3.9.6；[Python官方time.monotonic文档](https://docs.python.org/3/library/time.html#time.monotonic)说明macOS跨进程同钟保证从3.10起生效。因此**worker receipt中的18.414110625秒不作为独立可信生命周期证据**；58项合成检查只测门条件，没有验证这一平台假定。

本次实际时长采用监督器同进程的18.593763125秒保守上界；整体记录也在同一监督进程中取得，所以仍有本次远低于1680/1800秒的依据。该实现限制不改变已观察的256 MiB容量首败。没有新增时钟探针、自动升级环境或复跑；后续若另获授权，必须先解决该假定再审登记。journal编号25d2994a4863；P也记录登记前未识别此问题，见外部补充引用`outputs/knowledge/blender_workflow/2026-10-08_2118_bridge_coherent_numeric_plan_v29/reports/P_POSTRUN_CLOCK_LIMITATION.md`，随固定包绑定。

## 交接

`data/result_integrity_r2.json`和`logs/11_result_integrity_r2.log`为只读哈希、JSON完整性、记录/字节及receipt检查，**不是又一次几何验证**。原R1请求和343绑定、R2注册代码及380绑定、全部失败证据均保留。固定结果包交P→C独立核实际首败与证据；后续任何新实际任务另议，当前不自动重开数值或模型阶段。
