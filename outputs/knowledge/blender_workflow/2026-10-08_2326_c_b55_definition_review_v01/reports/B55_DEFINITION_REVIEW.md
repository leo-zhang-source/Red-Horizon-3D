# C 独立复验：B55 / EP1.1 六处定义

**结论：尚不能签为“六处定义全部闭合”。** B55 已把六个 `pair_tree` 调用的 scope、根、顺序和空调用规则具体化；66 表字段映射、旧 JSON 投影、五字段哈希、连续流和 marker 分界也比 B53 明确。当前主要普通技术缺项是非树表的**独立应有事件全集**：现有 79-site 清单给出发射位置和表达式，却没有逐 site 的调用域、循环键、分支条件和有序期望事件配方；文档在这里仍以“严格按冻结源表达式/纯函数语义”代替闭合清单。该缺口也使每节点 `origin` 的独立上游证明仍有条件。请 P 派原 B 在同一 EP1.1 范围补定义，再交 C 复验；不需要重问 A 同一设计许可。

## 固定输入与独立方法

- P36 C 派单：`C_B55_DEFINITION_REVIEW_TASK.md`，SHA-256 `5eae53892cceefd9bbfa47c967f18e6fda5f3dac3148dc5f70101e310e017a24`。B55 `fixed_handoff.json`，SHA-256 `c20d58508f8200d01d36225edb4f0f9bb55732582c856c9ffa07f8eba8594f11`。
- 完整阅读 B55 六主报告、`IMPLEMENTATION_REMAINS.md`、`reference_map_66.json`、`namespace_inventory.json`、`schema.json`、`budget_impact.json`、`VALIDATION.md`，并对照冻结的 20 个原登记脚本文本。C 没有导入或运行生产构造代码，没有读取真实几何值域、真实证据表、Blender、模型或渲染。
- [独立静态审计](../data/static_audit.json)：43/43 内部文件、60/60 外部引用 SHA 匹配；原 20 脚本 AST 中 79/79 直接 `emit` 与机器映射 79/79 对齐，6/6 `pair_tree` 对齐；66 表、66 namespace、247 条显式引用规则、29 阶段均可定位，未见重复表、重复指针或未知 namespace。预算机器大整数与逐表公式一致。第一次 C 审计日志的失败来自 C 把 `schema.all_tables` 说明字符串误当列表并把逐表 `N` 误作总表数；保留 [失败日志](../logs/01_static_audit.log)，修正 C 脚本后 [复跑成功](../logs/02_static_audit_corrected.log)。这不是 B55 错误。
- [独立小 literal](../data/literal_audit.json) 使用单独写出的旧 `Evidence.encode` 默认语义与 CPython JSONEncoder/parse 作旧端 oracle；17 项正反检查均为预期结果。记录的 `ru_maxrss` 分别约 19.5 MB、13.8 MB（macOS 原始字节口径）；合成 scope fixture 74 bytes。journal `--timeout 300` 已用；本机未设置或宣称已验证进程树 1 GiB 硬内存限额。没有把 literal 结果推广成真实全树/容量/OS 结论。

## 六点判定

|C2251 补点|本轮判定|依据与边界|
|---|---|---|
|1. 独立全集、六调用、全表/阶段|**六树 scope 定义基本闭合；非树事件全集未闭合**|`SCOPES_AND_COMPLETENESS.md` 的 I0–I5 父义务禁止自签，PA/HP/FP/KS/KO/RP 明列根、次序、空调用及 RP 四子族。原 `check_coherent.py` 的 `original_references→completions→side_roles→thickness`、`coherent_bridge.py` 的 bridge surface 排序及四侧固定顺序与之相符；缺整个 scope、空根遗漏、父循环可按定义拒绝。可是该文末仅指定 79 site＋“调用栈身份/iteration key/分支判据，严格按冻结源表达式/纯函数语义”。`static_audit.json` 每 site 实际只有 table、`file:line`、function、脚本 SHA、表达式；无 site→已证父全集、循环域、分支和期望数量/顺序的配方。例如 `qualify.py` 的 `boundary_highest` 由每 cell 的闭边界交点产生，`check_coherent.py:323` 的 `role_inventory_result.counts` 由全部角色事件累计；两者不由当前机器 79-site 条目独立枚举。全 66 表、29 阶段名称固定能拒绝整表/整阶段缺名，尚不足以拒绝这些 site 的整段应发事件遗漏。|
|2. 66 表字段/引用|**静态映射覆盖通过；独立来源有条件**|247 条规则含 namespace、owner、形状、nullable/optional、`@key`、前向 alias、`derived_from` 默认及 `legacy_self_label`；抽查 `references` 多 kind、`role_mapping` 多 caller、`source_relations.declared_source` nullable、`edge_classification_v2` 变体与原 emit 相符。未发现具体错表/site/path 的矛盾。每旧 JSON 节点 `origin` 的等值比较须先有第 1 点独立事件义务；仅凭行 sidecar 和 SHA 仍不能证明。`unknown_field` 的统一 origin 规则不可被当作未列 semantic ref 的开放兜底。|
|3. 旧 JSON 投影|**固定源码常见值域通过；子类边界需写清**|`Fraction`→两十进制字符串、tuple/set 顺序、数值字典 key、字面 `$q`、负零和 bool/int 区分，在 C 旧端 oracle 下与 B55 typed 编解码一致。重复投影 key、bytes 等被明确拒绝，属 admissibility 边界，未改数学值。一个真实旧端边界：CPython JSONEncoder 可编码 tuple 子类（C literal `namedtuple Pair(1,2)`→`[1,2]`），B55 原型 `legacy_projection` 因 `type(x) is tuple` 检查拒绝。冻结 20 源脚本未见创建容器子类；这未证明真实输出会受影响，但文档若称覆盖旧 encoder 全域，应改为 `isinstance` 等价或声明并静态证明固定输出只含精确内建容器类型。|
|4. 五字段哈希|**定义闭合，真实链未实现**|`seq/scope/meta/previous/payload` 恰好五字段的 ASCII canonical SHA-256；`sha256` 自身和 LF 不参加行 hash，完整六键行＋LF参加文件 SHA/字节数。C 独立重算和篡改反例符合。重算恶意 hash 仍受第 1、2 点语义门约束。B55 原型 `row()` 尚未强制 payload 无五提升键，但报告已明确该拒绝规则，属后续实现测试门。|
|5. 连续流与预算|**流规则闭合；公式只能作为宽松容量提示**|同表 begin→DFS→end、空 begin/end、不重开及整表 EOF 清楚；literal 拒绝缺 scope/表和重开。索引、待解析 ref、归并临时、sidecar均承诺计入 owner 表 256 MiB/总 2 GiB，写前精确预占不足即停。逐表 `M+N×R+3R×(N×R+M)` 算术与机器一致；但 `3R` 乘数尚未证明能覆盖同时存在的独立 expected/alias、origin、semantic ref、声明及归并临时的全部物理副本。它不能作为安全准入证明；以每次实际写入及仍存活临时文件精确预占/拒绝作为规范即可，并把公式标为示意性过量需求或补逐类字节归属证明。实际容量未知。|
|6. marker 分界|**文字定义闭合；OS 行为未验证**|marker 前限固定原始字节 hash 与控制元数据，创建 O_EXCL 即消费，fsync 文件/目录成功后才生产解释；解释字节重哈希；预核失败、历史已消费、损坏/未持久、TOCTOU 与启动失败均有规则。继承 J/S/W 同域计时与外层实际 exit。C literal 只检查状态机边界，不等于真实文件系统/三进程监督验证。|

## 给 P/B 的最小同范围修订

1. 为 79 个非树 emit site 增加机器可审的事件配方：绑定固定脚本 SHA、父义务 ID、调用/循环有序域、分支适用条件、零事件理由、期望 payload 来源及事件身份；同 site 的多调用和动态 `rec` 继承也须逐分支定义。允许共享闭合子规则，不能只重复“运行原纯函数语义”。至少用 `boundary_highest`、`role_inventory_result`、`minimum_distance_pairs` 和前向 `error_bounds→role_mapping` 做整段漏报反例。静态 79-site loc 清单可沿用。
2. 将每节点 origin 和 247 条 semantic_refs 的预期值接到上述独立事件配方；指出不带主表的 alias 在何父义务生成、何时必须落实主行。附一个“值与 SHA 均正确但漏整段非树事件”的负例，证明必须失败。
3. 明确 Π_old 容器子类的 admissible 范围；如固定源不产生，给出静态来源证明。预算公式若保留“上界”措辞，给出所有索引/归并副本计数证明；否则只保留写前精确预占门。

这些是协议定义中的普通技术收口。66 个真实 adapter、I0–I5 数学重算、bounded producer/codec/index、J/S/W 与 OS 故障注入仍是 `IMPLEMENTATION_REMAINS.md` 所列未来实现，本轮不据此否定已闭合的定义片段。没有生产数值、全树、真实包容量、模型或人工视觉验收结论。
