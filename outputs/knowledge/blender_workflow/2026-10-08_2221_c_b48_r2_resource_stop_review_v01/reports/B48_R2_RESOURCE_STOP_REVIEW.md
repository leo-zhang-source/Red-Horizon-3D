# C 独立只读核对：B48 R2 资源停止

## 限定结论

**`RESOURCE_STOP / evidence_size_limit` 作为本次唯一实际数值运行的首败可信；已落盘的九表是完整、可解析且哈希一致的 JSONL 前缀。** 触发点是 `bridge_parameter_arrangement` 的 `parameter_segment_pair_coverage` 单表 256 MiB 上限，不是几何反例、模型失败或整桥证明完成。数值额度 **1/1 已用**；R1 实际0次、R2实际1次；模型、Blender、渲染均0。没有重试，也没有在此 C 审核中重算生产几何。

完成边界仅是运行记录中的 `fixed_inventory_and_derived_references` 一阶段；其相应前缀文件和计数完整，但 C 本轮没有独立重证其中的数学命题。其余 **28 阶段未完成**，包括完整 R/P/h/W/Q、四板源资格、有限存储、误差、全部三维相交/包含、内部体积、足底距离与完整角色清单。`Eeval`、实际总量、重开、视觉均仍是未验证；不能把已写 220,140 个配对树节点当作全域覆盖证书。

## 固定绑定、唯一执行与哈希链

- B48 根 `data/final_handoff_r2.json` SHA-256 `e0e75555f270bfcde751a9c9f8066b88a0b4442b2d497c5586e7be1b6991103a`；C 流式重哈希 **111 本批文件＋315 外部输入＝426/426 一致**。R2 `workfiles/registration_r2/data/registration_request.json` SHA-256 `605884723e3f7ad99f191d8acd9b9bfc1f631c9810686f3e187ea39237da533f`；执行绑定 263 输入＋20 脚本＋16 范围记录＋81 运行依赖＝**380/380 当前一致**。监督记录的执行前后不一致列表均为空；历史前后机器状态依其固定监督记录，不伪称 C 在事后重建了过去状态。
- 注册 `argv`、`worker_argv`、journal 日志路径与超时1775秒和 P 授权文件一致。共享 `execution_started.json` 标记中的注册 SHA、授权 SHA、`numeric_execution=1` 和 `model_budget=0` 一致；实际 worker 退出码 **1**，监督终态 `not_completed`，没有强制终止事件或自动重试。
- `numeric_result.json` SHA 与 `worker_finalization.json` 的指针一致；`supervisor_result.json` SHA 与 `supervisor_finished.json` 的指针一致。`first_failure.json`、numeric、监督嵌套失败及最终 handoff 均记同一 `RESOURCE_STOP / evidence_size_limit`，见证表及字节数相同。注册29阶段、已完成1阶段、未完成28阶段互斥且全集吻合。
- 固定 `workfiles/registration_r2/data/state.json` 的 `P_execution_authorization` 仍是 `not_issued`，与已授权文件和实际标记不符。这是**状态字段滞后**，不能由它推出未授权、准许再跑或设计失败。证据优先级是固定 P 授权 SHA、共享 marker、实际 numeric/worker/supervisor receipts、B48 `final_handoff_r2`；P29 当前 `data/state.json` 同时写 `numeric_registered=true`、`numeric_used=1`、`numeric_remaining=0`，与这些实际证据一致。当前 P29 状态的 SHA 与读取时值另记 `data/bindings_and_receipts.json`，它是协调状态，不冒充生产前绑定。原B48证据不改，已另记错误 `8a5913a593e7`。

## 九表完整前缀与容量归因

C 逐行流式解析九个 JSONL，检查每行换行结束、对象可解析、完整行数、字节数和 SHA-256，均与 numeric 账本一致；没有把全表载入内存。逐表账见 `data/jsonl_prefix_audit.json`。

| 已落盘表 | 完整行 | 字节 |
|---|---:|---:|
| original_sources | 3,863 | 8,191,259 |
| source_sheet_connectivity | 1 | 299,547 |
| declared_sources | 87 | 140,472 |
| references | 3,878 | 6,482,103 |
| bridge_plane_audit | 1,840 | 3,845,677 |
| expected_M | 1 | 11,800 |
| parameter_chart | 2 | 4,410 |
| side_chain | 18 | 37,390 |
| parameter_segment_pair_coverage | **220,140** | **268,434,340** |

九表合计 **287,446,998 字节**。失败表最大完整行 54,105 字节；记录类别分别为 split_left 45,666、split_right 64,410、self_diagonal_or_reversed 43,168、tested 30,905、excluded 35,991。`numeric_result` 的输出预占计数是 **220,141**，比实际完整行多1；冻结 `Evidence.emit` 代码先 `reserve` 再检查待写行和容量，故第220,141次计入尝试而未落盘。失败见证记触发前单表268,434,340字节，距268,435,456字节上限只余 **1,116 字节**。总证据上限扣元数据预留后尚余 **1,855,842,346 字节**，而单记录先受 4 MiB 上限约束；因此本次失败是**单文件容量侧**，并非总容量侧。被拒行的确切字节未保存，C 不臆测其内容。

对全部220,140行逐行重新编码字段键和值、**不计字段之间逗号**，五个值各自全表相同的来源/状态字段占：`authoritative_inputs` 154,978,560、`input_path` 26,857,080、`input_sha256` 17,831,340、`json_pointer` 3,742,380、`status` 11,887,560字节；合计 **215,296,920 字节＝失败表的80.204686%**。这说明当前证据表示中的重复元数据主导已写前缀大小。它不证明只压缩或删除字段便能完成未生成的配对树，更不授权削弱来源可追溯性。

## 资源、时钟和可信边界

监督器**同一进程**从 worker launch 到观察退出为 **18.593763125秒**；最终正常保存后整体记录 **18.859170583秒**。151次、0.1秒间隔的监督器及其进程树 RSS 样本峰值 **92,946,432字节**；采样间瞬时峰值未知。监督 `stop=null`、异常和终止事件为空。实际首败远早于 worker 1680秒/整体1800秒或 RSS 早停门，且明确由证据写入代码抛出容量错误。

冻结运行环境是 macOS CPython **3.9.6**。监督器把自己的 `time.monotonic()` launch 值写给 worker；worker 用自身 `time.monotonic()` 减该值，并在 receipt 中得到 **18.414110625秒**。按 [Python 官方 `time.monotonic` 文档](https://docs.python.org/3/library/time.html#time.monotonic)，macOS 上该时钟“所有进程同一基准”的变更发生在 Python 3.10；因此在本固定 3.9 环境中，C **不把 worker receipt 差值当独立可信的生命周期或未来成功门证据**。监督器自身进程内的 launch→观察退出和最终保存时长仍可用于本次失败运行的保守时限核对。58项合成控制没有验证跨进程时钟语义；C 未运行新探针、升级 Python 或重跑 worker。

## 后续可审修订方向，当前不实施

若 P/A 另行考虑新任务，可先审一份**保持逐行来源可追溯**的证据表示修订：将本表五个恒同的来源字段绑定为固定、哈希保护的表级元数据，并让每行引用该绑定；保留行级 ID、分类、原始 left/right 与推导链，先用静态/合成预算证明完整树的最坏容量仍有界。实际后续树大小未知，不能预言修订后必完成。另需把 worker 的限时测量改成进程内起止，或只用监督器同进程观察量作全生命周期门；修改后先按实际 runtime/代码 SHA 重新审登记。以上只是可审方向，**不增加额度、不改本固定证据、不启动新生产**。

## C 审计证据

`data/bindings_and_receipts.json`、`data/jsonl_prefix_audit.json`、`data/clock_resource_audit.json` 与 `logs/01_bindings_and_receipts.log`、`logs/04_jsonl_capacity_side.log`、`logs/05_bindings_state_discrepancy.log`、`logs/06_bindings_P29_state.log`、`logs/03_clock_resource_audit.log`。所有 C 验证命令经 `project_journal.py run`，每命令限制300秒/1GiB；本轮没有打开 Blender、写模型、运行 B worker 或生产几何。官方文档判断与固定代码路径分开记录，时钟结论不依赖新增本机探针。
